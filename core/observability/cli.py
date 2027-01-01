"""CLI for the common SIMORGH activity report."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .journal import Journal, ReportingError


def _dump(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="simorgh-report")
    parser.add_argument("--log", help="JSONL journal path; defaults to SIMORGH_EVENT_LOG or XDG state")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("verify", help="verify the complete hash chain")

    tail = sub.add_parser("tail", help="show recent events")
    tail.add_argument("--limit", type=int, default=30)
    tail.add_argument("--actor-id")
    tail.add_argument("--event-type")
    tail.add_argument("--action-id")

    summary = sub.add_parser("summary", help="aggregate events by actor, type, state, and source coverage")
    summary.add_argument("--actor-id", help="restrict summary to one actor")

    sub.add_parser("emit-json", help="read one event object from stdin and append it")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    journal = Journal(args.log) if args.log else Journal()
    try:
        if args.command == "verify":
            result = journal.verify()
            _dump(result)
            return 0 if result["ok"] else 2

        if args.command == "tail":
            _dump(journal.tail(
                args.limit,
                actor_id=args.actor_id,
                event_type=args.event_type,
                action_id=args.action_id,
            ))
            return 0

        if args.command == "summary":
            _dump(journal.summary(actor_id=args.actor_id))
            return 0

        if args.command == "emit-json":
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError("stdin payload must be one JSON object")
            if "event_type" not in payload or "actor" not in payload:
                raise ValueError("payload requires event_type and actor")
            if payload["event_type"] in {"approval.granted", "approval.denied", "approval.revoked"}:
                raise PermissionError(
                    "CLI event input cannot assert an approval decision; "
                    "only an integrated governance boundary may record that result"
                )
            record = journal.emit(**payload)
            _dump({
                "accepted": True,
                "sequence": record["sequence"],
                "event_id": record["event"]["event_id"],
                "event_hash": record["event_hash"],
            })
            return 0

        return 2
    except (ReportingError, PermissionError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print("simorgh-report: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
