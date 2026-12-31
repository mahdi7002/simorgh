"""Small append-only, hash-chained activity journal.

Runtime dependencies: Python standard library only.
Target: Linux/POSIX, including CPU-only and low-memory systems.

This is an audit/reporting sink, not an authentication system or an OS-wide
monitor. Only components that emit events are represented in the journal.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import stat
import uuid
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, Optional

SCHEMA_VERSION = "1.0"
GENESIS_HASH = "0" * 64
MAX_RECORD_BYTES = 32768
MAX_TEXT_CHARS = 2048
MAX_COLLECTION_ITEMS = 64

_SECRET_KEY = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|authorization|cookie|credential|private[_-]?key)",
    re.IGNORECASE,
)
_PRIVATE_PAYLOAD_KEY = re.compile(
    r"^(raw[_-]?content|prompt|user[_-]?input|response[_-]?text|stdout|stderr|"
    r"shell[_-]?command|command[_-]?line|command|clipboard|payload|raw[_-]?output)$",
    re.IGNORECASE,
)
_SECRET_VALUE = re.compile(
    r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/-]+=*|"
    r"\b(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)\s*[:=]\s*[^\s,;]+"
)
_EVENT_TYPE = re.compile(r"^[a-z][a-z0-9_.-]{0,95}$")
_ALLOWED_ACTOR_KINDS = {"human", "agent", "service", "tool", "system", "process"}
_ALLOWED_RISKS = {"low", "medium", "high", "critical", "unknown"}
_ALLOWED_APPROVALS = {"not_required", "pending", "approved", "denied", "revoked", "unknown"}
_DURABLE_EVENT_TYPES = {
    "approval.granted",
    "approval.denied",
    "approval.revoked",
    "action.completed",
    "action.failed",
    "action.verified",
    "action.rolled_back",
}

DEFAULT_LOG_PATH = Path(
    os.environ.get(
        "SIMORGH_EVENT_LOG",
        str(Path.home() / ".local" / "state" / "simorgh" / "activity.jsonl"),
    )
).expanduser()


class ReportingError(RuntimeError):
    """Base error for reporting operations."""


class IntegrityError(ReportingError):
    """Raised when the journal tail or hash chain is invalid."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _canonical_bytes(value: Dict[str, Any]) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _safe_value(value: Any, depth: int = 0) -> Any:
    """Bound event metadata and redact values under secret-looking keys."""
    if depth > 6:
        return "[DEPTH_LIMIT]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        text = _SECRET_VALUE.sub(lambda m: (m.group(1) or m.group(2)) + "[REDACTED]", value)
        return text[:MAX_TEXT_CHARS]
    if isinstance(value, dict):
        result = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_COLLECTION_ITEMS:
                result["_truncated"] = True
                break
            safe_key = str(key)[:120]
            if _SECRET_KEY.search(safe_key):
                result[safe_key] = "[REDACTED]"
            elif _PRIVATE_PAYLOAD_KEY.search(safe_key):
                result[safe_key] = "[OMITTED_BY_PRIVACY_POLICY]"
            else:
                result[safe_key] = _safe_value(item, depth + 1)
        return result
    if isinstance(value, set):
        items = sorted(value, key=lambda item: str(item))
        return [_safe_value(item, depth + 1) for item in items[:MAX_COLLECTION_ITEMS]]
    if isinstance(value, (list, tuple)):
        return [_safe_value(item, depth + 1) for item in value[:MAX_COLLECTION_ITEMS]]
    return str(value)[:MAX_TEXT_CHARS]


def _validate_actor(actor: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(actor, dict):
        raise ValueError("actor must be an object")
    actor_id = str(actor.get("id", "")).strip()
    kind = str(actor.get("kind", "")).strip().lower()
    name = str(actor.get("name", "")).strip()
    if not actor_id or not name or kind not in _ALLOWED_ACTOR_KINDS:
        raise ValueError("actor requires id, name, and a supported kind")
    return {
        "id": _safe_value(actor_id[:160]),
        "kind": kind,
        "name": _safe_value(name[:160]),
        "provider": _safe_value(str(actor.get("provider", ""))[:120]) or None,
        "version": _safe_value(str(actor.get("version", ""))[:80]) or None,
    }


def _event_hash(sequence: int, event: Dict[str, Any], previous_hash: str) -> str:
    payload = {
        "sequence": sequence,
        "event": event,
        "previous_hash": previous_hash,
    }
    return hashlib.sha256(_canonical_bytes(payload)).hexdigest()


def _check_regular_file(path: Path) -> None:
    if path.is_symlink():
        raise ReportingError("refusing symlink journal/lock path: %s" % path)
    if path.exists() and not stat.S_ISREG(path.stat().st_mode):
        raise ReportingError("journal/lock path is not a regular file: %s" % path)


def _read_last_record(fd: int) -> Optional[Dict[str, Any]]:
    """Read only the last JSONL record, without loading the full journal."""
    end = os.lseek(fd, 0, os.SEEK_END)
    if end == 0:
        return None

    position = end
    os.lseek(fd, end - 1, os.SEEK_SET)
    if os.read(fd, 1) == b"\n":
        position -= 1

    chunks = []
    total = 0
    while position > 0:
        start = max(0, position - 4096)
        os.lseek(fd, start, os.SEEK_SET)
        chunk = os.read(fd, position - start)
        marker = chunk.rfind(b"\n")
        if marker >= 0:
            tail = chunk[marker + 1 :]
            chunks.append(tail)
            total += len(tail)
            line = b"".join(reversed(chunks))
            break
        chunks.append(chunk)
        total += len(chunk)
        if total > MAX_RECORD_BYTES:
            raise IntegrityError("last journal record exceeds maximum size")
        position = start
    else:
        line = b"".join(reversed(chunks))

    if not line:
        raise IntegrityError("journal ends with an empty record")
    try:
        record = json.loads(line.decode("utf-8"))
    except Exception as exc:
        raise IntegrityError("last journal record is not valid JSON") from exc
    if not isinstance(record, dict):
        raise IntegrityError("last journal record is not an object")
    return record


def _validate_record(record: Dict[str, Any], expected_sequence: int, previous_hash: str) -> str:
    try:
        sequence = record["sequence"]
        event = record["event"]
        recorded_previous = record["previous_hash"]
        recorded_hash = record["event_hash"]
    except KeyError as exc:
        raise IntegrityError("journal record missing field: %s" % exc) from exc
    if sequence != expected_sequence:
        raise IntegrityError("sequence mismatch at record %s" % expected_sequence)
    if recorded_previous != previous_hash:
        raise IntegrityError("previous hash mismatch at record %s" % expected_sequence)
    if not isinstance(event, dict):
        raise IntegrityError("event payload is not an object")
    calculated = _event_hash(sequence, event, previous_hash)
    if calculated != recorded_hash:
        raise IntegrityError("event hash mismatch at record %s" % expected_sequence)
    return calculated


class Journal:
    """Append-only local event journal with a SHA-256 integrity chain."""

    def __init__(self, path: Optional[os.PathLike] = None, fsync_critical: bool = True):
        self.path = Path(path if path is not None else DEFAULT_LOG_PATH).expanduser()
        self.fsync_critical = bool(fsync_critical)
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    def emit(
        self,
        event_type: str,
        actor: Dict[str, Any],
        *,
        action_id: Optional[str] = None,
        action_name: Optional[str] = None,
        target_ref: Optional[str] = None,
        risk: str = "unknown",
        state: Optional[str] = None,
        summary: str = "",
        approval_state: str = "not_required",
        approver_id: Optional[str] = None,
        approver_kind: Optional[str] = None,
        approval_reason: Optional[str] = None,
        run_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        parent_event_id: Optional[str] = None,
        evidence_refs: Optional[Iterable[Any]] = None,
        resources: Optional[Dict[str, Any]] = None,
        attributes: Optional[Dict[str, Any]] = None,
        classification: str = "internal",
        durable: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if not isinstance(event_type, str) or not _EVENT_TYPE.match(event_type):
            raise ValueError("invalid event_type")
        if risk not in _ALLOWED_RISKS:
            raise ValueError("invalid risk")
        if approval_state not in _ALLOWED_APPROVALS:
            raise ValueError("invalid approval_state")
        if event_type in {"approval.granted", "approval.denied", "approval.revoked"}:
            checked_actor = _validate_actor(actor)
            if checked_actor["kind"] != "human":
                raise PermissionError("approval decisions must be emitted by a human actor")
            if approver_kind != "human" or approver_id != checked_actor["id"]:
                raise PermissionError("approval record must identify the emitting human actor")
            expected_state = {
                "approval.granted": "approved",
                "approval.denied": "denied",
                "approval.revoked": "revoked",
            }[event_type]
            if approval_state != expected_state:
                raise ValueError("approval event/state mismatch")
        if classification not in {"public", "internal", "private"}:
            raise ValueError("classification must be public, internal, or private")
        if attributes is not None and not isinstance(attributes, dict):
            raise ValueError("attributes must be an object")
        if resources is not None and not isinstance(resources, dict):
            raise ValueError("resources must be an object")

        safe_evidence = []
        for item in list(evidence_refs or [])[:MAX_COLLECTION_ITEMS]:
            if isinstance(item, str):
                safe_evidence.append({"ref": _safe_value(item[:500])})
            elif isinstance(item, dict):
                safe_evidence.append(_safe_value(item))
            else:
                raise ValueError("evidence references must be strings or objects")

        event = {
            "schema_version": SCHEMA_VERSION,
            "event_id": str(uuid.uuid4()),
            "timestamp_utc": _utc_now(),
            "actor": _validate_actor(actor),
            "event_type": event_type,
            "action": {
                "id": str(action_id)[:160] if action_id else None,
                "name": _safe_value(str(action_name)[:200]) if action_name else None,
                "target_ref": _safe_value(str(target_ref)[:500]) if target_ref else None,
                "risk": risk,
                "state": str(state)[:80] if state else None,
            },
            "approval": {
                "state": approval_state,
                "approver_id": str(approver_id)[:160] if approver_id else None,
                "approver_kind": str(approver_kind)[:40] if approver_kind else None,
                "reason": _safe_value(approval_reason) if approval_reason else None,
            },
            "run": {
                "id": str(run_id)[:160] if run_id else None,
                "trace_id": str(trace_id)[:160] if trace_id else None,
                "parent_event_id": str(parent_event_id)[:160] if parent_event_id else None,
            },
            "result": {
                "state": str(state)[:80] if state else None,
                "summary": _safe_value(summary),
            },
            "evidence": safe_evidence,
            "resources": _safe_value(resources or {}),
            "privacy": {
                "classification": classification,
                "content_payload_stored": False,
            },
            "attributes": _safe_value(attributes or {}),
        }

        if len(_canonical_bytes(event)) > MAX_RECORD_BYTES - 1024:
            raise ValueError("event exceeds maximum record size")

        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        _check_regular_file(self.path)
        _check_regular_file(self.lock_path)

        nofollow = getattr(os, "O_NOFOLLOW", 0)
        lock_fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR | nofollow, 0o600)
        journal_fd = None
        try:
            if not stat.S_ISREG(os.fstat(lock_fd).st_mode):
                raise ReportingError("lock path is not a regular file")
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            journal_fd = os.open(
                str(self.path),
                os.O_CREAT | os.O_RDWR | os.O_APPEND | nofollow,
                0o600,
            )
            if not stat.S_ISREG(os.fstat(journal_fd).st_mode):
                raise ReportingError("journal path is not a regular file")
            last = _read_last_record(journal_fd)
            if last is None:
                sequence, previous_hash = 1, GENESIS_HASH
            else:
                try:
                    last_sequence = int(last["sequence"])
                    last_hash = str(last["event_hash"])
                except Exception as exc:
                    raise IntegrityError("invalid journal tail metadata") from exc
                _validate_record(last, last_sequence, last.get("previous_hash"))
                sequence, previous_hash = last_sequence + 1, last_hash

            record = {
                "sequence": sequence,
                "event": event,
                "previous_hash": previous_hash,
            }
            record["event_hash"] = _event_hash(sequence, event, previous_hash)
            line = _canonical_bytes(record) + b"\n"
            if len(line) > MAX_RECORD_BYTES:
                raise ValueError("serialized event exceeds maximum record size")
            view = memoryview(line)
            while view:
                written = os.write(journal_fd, view)
                view = view[written:]
            should_sync = self.fsync_critical if durable is None else bool(durable)
            if should_sync and (event_type in _DURABLE_EVENT_TYPES or durable is True):
                os.fsync(journal_fd)
            return record
        finally:
            if journal_fd is not None:
                os.close(journal_fd)
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def verify(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"ok": True, "records": 0, "last_hash": GENESIS_HASH, "error": None}
        _check_regular_file(self.path)
        previous_hash = GENESIS_HASH
        expected_sequence = 1
        try:
            with self.path.open("rb") as stream:
                for line_number, raw in enumerate(stream, 1):
                    if not raw.endswith(b"\n"):
                        raise IntegrityError("missing final newline at record %s" % line_number)
                    if len(raw) > MAX_RECORD_BYTES:
                        raise IntegrityError("record exceeds maximum size at line %s" % line_number)
                    try:
                        record = json.loads(raw.decode("utf-8"))
                    except Exception as exc:
                        raise IntegrityError("invalid JSON at line %s" % line_number) from exc
                    previous_hash = _validate_record(record, expected_sequence, previous_hash)
                    expected_sequence += 1
            return {
                "ok": True,
                "records": expected_sequence - 1,
                "last_hash": previous_hash,
                "error": None,
            }
        except Exception as exc:
            return {
                "ok": False,
                "records": expected_sequence - 1,
                "last_hash": previous_hash,
                "error": str(exc),
            }

    def iter_records(self) -> Iterator[Dict[str, Any]]:
        if not self.path.exists():
            return
        _check_regular_file(self.path)
        with self.path.open("r", encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    yield json.loads(line)

    def tail(
        self,
        limit: int = 50,
        actor_id: Optional[str] = None,
        event_type: Optional[str] = None,
        action_id: Optional[str] = None,
    ) -> list:
        if limit < 1 or limit > 500:
            raise ValueError("limit must be between 1 and 500")
        if not self.verify()["ok"]:
            raise IntegrityError("journal verification failed; refusing report")
        selected = deque(maxlen=limit)
        for record in self.iter_records():
            event = record["event"]
            if actor_id and event.get("actor", {}).get("id") != actor_id:
                continue
            if event_type and event.get("event_type") != event_type:
                continue
            if action_id and event.get("action", {}).get("id") != action_id:
                continue
            selected.append(record)
        return list(selected)

    def summary(self, actor_id: Optional[str] = None) -> Dict[str, Any]:
        verification = self.verify()
        if not verification["ok"]:
            raise IntegrityError("journal verification failed; refusing report")
        actors = Counter()
        event_types = Counter()
        states = Counter()
        source_coverage = {}
        for record in self.iter_records():
            event = record["event"]
            actor = event.get("actor", {})
            if actor_id and actor.get("id") != actor_id:
                continue
            actors["%s (%s)" % (actor.get("name", "?"), actor.get("kind", "?"))] += 1
            event_types[event.get("event_type", "unknown")] += 1
            state = event.get("result", {}).get("state")
            if state:
                states[state] += 1
            if event.get("event_type") == "source.coverage":
                attributes = event.get("attributes", {})
                source_id = attributes.get("source_id")
                if source_id:
                    source_coverage[source_id] = {
                        "name": attributes.get("source_name"),
                        "status": attributes.get("coverage_status"),
                        "actor": actor.get("name"),
                    }
        return {
            "verification": verification,
            "by_actor": dict(actors),
            "by_event_type": dict(event_types),
            "by_state": dict(states),
            "source_coverage": source_coverage,
        }


class Reporter:
    """Convenience adapter shared by agents, tools, services, and humans."""

    def __init__(
        self,
        journal: Journal,
        actor_id: str,
        actor_kind: str,
        actor_name: str,
        provider: Optional[str] = None,
        version: Optional[str] = None,
    ):
        self.journal = journal
        self.actor = {
            "id": actor_id,
            "kind": actor_kind,
            "name": actor_name,
            "provider": provider,
            "version": version,
        }
        _validate_actor(self.actor)

    def record(self, event_type: str, **kwargs: Any) -> Dict[str, Any]:
        return self.journal.emit(event_type, self.actor, **kwargs)

    def proposed(self, action_id: str, action_name: str, target_ref: str, risk: str, summary: str = "") -> Dict[str, Any]:
        return self.record(
            "action.proposed", action_id=action_id, action_name=action_name,
            target_ref=target_ref, risk=risk, state="proposed", summary=summary,
            approval_state="pending",
        )

    def approval_requested(self, action_id: str, summary: str = "") -> Dict[str, Any]:
        return self.record(
            "approval.requested", action_id=action_id, state="pending_approval",
            summary=summary, approval_state="pending",
        )

    def approval(self, action_id: str, approved: bool, reason: str = "") -> Dict[str, Any]:
        if self.actor["kind"] != "human":
            raise PermissionError("only a human actor may emit an approval decision")
        return self.record(
            "approval.granted" if approved else "approval.denied",
            action_id=action_id,
            state="approved" if approved else "denied",
            summary="human approval decision",
            approval_state="approved" if approved else "denied",
            approver_id=self.actor["id"],
            approver_kind="human",
            approval_reason=reason,
        )

    def started(self, action_id: str, action_name: str, target_ref: str, risk: str = "unknown") -> Dict[str, Any]:
        return self.record(
            "action.started", action_id=action_id, action_name=action_name,
            target_ref=target_ref, risk=risk, state="started",
        )

    def completed(self, action_id: str, summary: str = "", evidence_refs: Optional[Iterable[Any]] = None) -> Dict[str, Any]:
        return self.record(
            "action.completed", action_id=action_id, state="completed",
            summary=summary, evidence_refs=evidence_refs,
        )

    def failed(self, action_id: str, summary: str = "") -> Dict[str, Any]:
        return self.record("action.failed", action_id=action_id, state="failed", summary=summary)

    def verified(self, action_id: str, summary: str = "", evidence_refs: Optional[Iterable[Any]] = None) -> Dict[str, Any]:
        return self.record(
            "action.verified", action_id=action_id, state="verified",
            summary=summary, evidence_refs=evidence_refs,
        )

    def rolled_back(self, action_id: str, summary: str = "", evidence_refs: Optional[Iterable[Any]] = None) -> Dict[str, Any]:
        return self.record(
            "action.rolled_back", action_id=action_id, state="rolled_back",
            summary=summary, evidence_refs=evidence_refs,
        )

    def source_coverage(self, source_id: str, source_name: str, status: str, version: Optional[str] = None) -> Dict[str, Any]:
        allowed = {"instrumented", "partial", "not_available", "not_integrated"}
        if status not in allowed:
            raise ValueError("invalid coverage status")
        attributes = {
            "source_id": source_id,
            "source_name": source_name,
            "coverage_status": status,
        }
        if version:
            attributes["version"] = version
        return self.record(
            "source.coverage",
            action_name="register-reporting-source",
            state=status,
            summary="reporting integration coverage updated",
            attributes=attributes,
        )
