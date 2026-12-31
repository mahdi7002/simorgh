#!/usr/bin/env python3
"""Temporary-file benchmark for SIMORGH's low-resource reporting journal."""
import argparse
import json
import platform
import resource
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.observability import Journal, Reporter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=int, default=2000)
    args = parser.parse_args()
    if args.events < 1 or args.events > 100000:
        parser.error("--events must be between 1 and 100000")

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="simorgh-report-bench-") as temp:
        path = Path(temp) / "benchmark.jsonl"
        journal = Journal(path, fsync_critical=False)
        reporter = Reporter(journal, "service:bench", "service", "report-benchmark")
        for index in range(args.events):
            reporter.record(
                "benchmark.sample",
                action_id="sample-%d" % index,
                summary="synthetic metadata-only benchmark event",
                resources={"sample_index": index},
            )
        verification = journal.verify()
        elapsed = time.monotonic() - started
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        peak_rss_kib = usage if sys.platform.startswith("linux") else None
        report = {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "events_written": args.events,
            "journal_bytes": path.stat().st_size,
            "verification": verification,
            "elapsed_seconds": round(elapsed, 4),
            "process_peak_rss_kib_linux_only": peak_rss_kib,
            "temporary_data_removed_on_exit": True,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if verification.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
