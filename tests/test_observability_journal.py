import json
import multiprocessing
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.observability import IntegrityError, Journal, Reporter


def _agent(journal, name="Qwen", provider="qwen"):
    return Reporter(
        journal,
        actor_id="agent:%s" % name.lower(),
        actor_kind="agent",
        actor_name=name,
        provider=provider,
        version="test",
    )


def test_append_verify_and_summary(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    agent = _agent(journal)
    agent.proposed("a-1", "read-only-audit", "workspace://simorgh", "low", "inspect source")
    agent.started("a-1", "read-only-audit", "workspace://simorgh")
    agent.completed("a-1", "audit complete", evidence_refs=[{"ref": "artifact://audit", "sha256": "abc"}])

    assert journal.verify()["ok"] is True
    assert journal.verify()["records"] == 3
    summary = journal.summary()
    assert summary["by_event_type"]["action.proposed"] == 1
    assert summary["by_actor"]["Qwen (agent)"] == 3


def test_human_approval_is_a_distinct_event(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    agent = _agent(journal)
    human = Reporter(journal, "human:local", "human", "Local operator")

    agent.approval_requested("a-2")
    human.approval("a-2", True, "approved after review")

    approval = journal.tail(10)[-1]["event"]
    assert approval["event_type"] == "approval.granted"
    assert approval["approval"]["approver_kind"] == "human"
    assert approval["approval"]["state"] == "approved"


def test_agent_cannot_emit_human_approval(tmp_path):
    reporter = _agent(Journal(tmp_path / "activity.jsonl"))
    with pytest.raises(PermissionError):
        reporter.approval("a-3", True, "not allowed")


def test_agent_cannot_bypass_approval_helper_with_generic_record(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    agent = _agent(journal)
    with pytest.raises(PermissionError):
        agent.record(
            "approval.granted",
            action_id="a-5",
            approval_state="approved",
            approver_id="agent:qwen",
            approver_kind="human",
        )
    assert journal.verify()["records"] == 0


def test_secret_fields_are_redacted(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    _agent(journal).record(
        "tool.result",
        attributes={"api_token": "do-not-store", "safe": "ok", "nested": {"password": "hidden"}},
    )
    event = journal.tail(1)[0]["event"]
    assert event["attributes"]["api_token"] == "[REDACTED]"
    assert event["attributes"]["nested"]["password"] == "[REDACTED]"
    assert event["attributes"]["safe"] == "ok"


def test_private_payload_attributes_are_omitted(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    _agent(journal).record(
        "tool.result",
        attributes={"stdout": "private command output", "safe_ref": "artifact://x"},
    )
    event = journal.tail(1)[0]["event"]
    assert event["attributes"]["stdout"] == "[OMITTED_BY_PRIVACY_POLICY]"
    assert event["attributes"]["safe_ref"] == "artifact://x"


def test_tampering_is_detected_and_append_fails_closed(tmp_path):
    path = tmp_path / "activity.jsonl"
    journal = Journal(path)
    _agent(journal).record("observation", summary="original")

    record = json.loads(path.read_text(encoding="utf-8"))
    record["event"]["result"]["summary"] = "tampered"
    path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")

    assert journal.verify()["ok"] is False
    with pytest.raises(IntegrityError):
        _agent(journal).record("observation", summary="must not append")


def test_refuses_symlink_journal(tmp_path):
    real = tmp_path / "real.jsonl"
    real.write_text("", encoding="utf-8")
    link = tmp_path / "linked.jsonl"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation unavailable")

    with pytest.raises(Exception):
        _agent(Journal(link)).record("observation")


def test_cli_json_emitter_roundtrip(tmp_path, monkeypatch, capsys):
    import io
    from core.observability.cli import main

    payload = {
        "event_type": "action.verified",
        "actor": {"id": "agent:hama", "kind": "agent", "name": "Hama", "provider": "hama"},
        "action_id": "a-4",
        "state": "verified",
        "summary": "verification passed",
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert main(["--log", str(tmp_path / "activity.jsonl"), "emit-json"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["accepted"] is True
    assert Journal(tmp_path / "activity.jsonl").verify()["records"] == 1



def test_cli_cannot_assert_human_approval(tmp_path, monkeypatch, capsys):
    import io
    from core.observability.cli import main

    payload = {
        "event_type": "approval.granted",
        "actor": {"id": "human:claimed", "kind": "human", "name": "claimed human"},
        "action_id": "sensitive-change",
        "approval_state": "approved",
        "approver_id": "human:claimed",
        "approver_kind": "human",
        "summary": "forged approval assertion",
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    journal_path = tmp_path / "activity.jsonl"
    assert main(["--log", str(journal_path), "emit-json"]) == 2
    capsys.readouterr()
    assert Journal(journal_path).verify()["records"] == 0


def test_middle_record_tampering_is_detected_before_reporting(tmp_path):
    path = tmp_path / "activity.jsonl"
    journal = Journal(path)
    reporter = _agent(journal)
    reporter.record("observation", summary="first")
    reporter.record("observation", summary="second")

    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    records[0]["event"]["result"]["summary"] = "modified-middle"
    path.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in records) + "\n",
        encoding="utf-8",
    )

    assert journal.verify()["ok"] is False
    with pytest.raises(IntegrityError):
        journal.tail(10)
    with pytest.raises(IntegrityError):
        journal.summary()


def _concurrent_writer(path, worker_id):
    journal = Journal(path)
    reporter = Reporter(
        journal,
        actor_id="service:worker-%s" % worker_id,
        actor_kind="service",
        actor_name="worker-%s" % worker_id,
    )
    for index in range(10):
        reporter.record("worker.tick", action_id="%s:%s" % (worker_id, index))


def test_concurrent_process_appends_keep_one_valid_chain(tmp_path):
    context = multiprocessing.get_context("spawn")
    path = str(tmp_path / "concurrent.jsonl")
    processes = [
        context.Process(target=_concurrent_writer, args=(path, worker_id))
        for worker_id in range(4)
    ]
    for process in processes:
        process.start()
    for process in processes:
        process.join(30)
        if process.is_alive():
            process.terminate()
            process.join(5)
        assert process.exitcode == 0

    result = Journal(path).verify()
    assert result["ok"] is True
    assert result["records"] == 40


def test_source_coverage_is_visible_and_latest_status_wins(tmp_path):
    journal = Journal(tmp_path / "activity.jsonl")
    agent = _agent(journal)
    agent.source_coverage("agent:qwen", "Qwen adapter", "partial", "0.1")
    agent.source_coverage("agent:qwen", "Qwen adapter", "instrumented", "0.2")
    summary = journal.summary()
    assert summary["source_coverage"]["agent:qwen"]["status"] == "instrumented"
