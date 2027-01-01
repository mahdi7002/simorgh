# Activity reporting prototype evidence

Date: 2027-01-01
Status: **REVIEWED PROTOTYPE — NOT RELEASE ACCEPTANCE**.

This file deliberately separates prototype checks from end-user machine
acceptance. No production agent adapter, live dashboard, or system-wide monitor
has been verified.

## Reproducible review-copy checks

The review copy was extracted into an isolated temporary directory. No project
checkout, main database, or user's untracked worktree was changed.

| Check | Result | Scope |
|---|---|---|
| Earlier regression run | 10 passed, 1 failed | Original 10-second process join timed out; it was a harness timeout, not a demonstrated journal assertion failure |
| Adjusted regression run | 11 passed | Review copy after increasing multi-process join allowance to 30 seconds |
| Hardened review-copy suite | 13 passed in 14.71 seconds | Review copy with CLI approval-assertion guard and middle-record tamper tests |
| Multi-process append | 40/40 records, chain verified | 4 processes × 10 events |
| Tail tamper detection | PASS | Modified last record is rejected and next append fails |
| Middle tamper detection | PASS for verification/reporting | Full verify fails; tail and summary refuse to display a broken chain |
| Append after middle tamper | **KNOWN LIMITATION** | Current append path validates only the last record, not the entire historical chain; a middle-record edit can be detected by verify/report but may not block a later append |
| CLI approval spoof guard | PASS in hardened review copy | emit-json rejects approval.granted/denied/revoked regardless of a caller-supplied human actor label |
| Python API actor identity | **NOT AUTHENTICATED** | actor.kind=human is an assertion, not proof of the calling process or human identity |
| Secret-field redaction | PASS | Tested key-based redaction |
| Private payload key omission | PASS | Tested stdout field omission; arbitrary sensitive text in free-form summaries is not automatically recognized |
| CLI JSON emitter | PASS | Synthetic Hama-labelled event; no Hama process was connected |
| Python 3.8 grammar | PASS | Seven files parsed with Python 3.13 AST grammar feature_version=(3,8); Python 3.8 runtime not executed |

## Synthetic benchmark

Measured in the isolated Linux review container using the review-copy journal:

- Python: 3.13.5
- Platform: Linux 6.18.64 x86_64, glibc 2.41
- Events: 2,000
- Journal bytes: 1,788,673
- Elapsed times observed across runs: 0.7792–1.1464 seconds
- Peak process RSS observed: approximately 96,008–96,016 KiB
- GPU/model dependency: none
- Benchmark journal: temporary; removed at process exit
- A separate run completed with ulimit -v 524288; this is a virtual-address-space limit, not a physical-RAM measurement.

These are container measurements, not measurements on the owner's i5-4460,
GT 730, Linux Mint machine, or a sub-1-GiB target.

## Adversarial review findings

1. The hash chain detects modifications when the entire journal is verified.
   The append fast path checks the last record only. It does not rescan every
   previous record before each append, because doing so would cause cumulative
   O(n²) work on a growing log. A bounded-segment/checkpoint design is needed
   before claiming append-time detection of arbitrary historical tampering.
2. Hash chaining does not authenticate writers and cannot independently detect
   truncation to a valid earlier prefix without an external checkpoint.
3. The CLI now refuses approval-decision event types. The Python API still
   records a human actor identity supplied by the caller; it is not a trusted
   authentication boundary. Only the existing Governance/Human Gate may
   authorize changes, and the reporting journal must never grant permission.
4. Key-based redaction cannot reliably identify every personal or confidential
   string in an arbitrary summary. Adapters must send metadata and evidence
   references, not raw prompts, transcripts, command output, or private content.

## Not verified

- Actual Hama, Qwen, or Gemma process integration.
- Live SIMORGH API, dashboard, RunCoordinator, local backend, terminal gateway,
  browser, Speech Studio, CityWorld, or Mother integration.
- All-process or operating-system-wide activity coverage.
- Physical RAM under 1 GiB on a real target device.
- Oldest supported Python runtime execution.
- Windows/macOS support; the current lock implementation uses POSIX fcntl.
- Log rotation, long-term retention, export/import reconciliation, and multi-host
  aggregation.
- CI execution for this new branch.
- Merge, deployment, or canonical DB migration.

Consequently, production readiness, complete activity coverage, and low-memory
hardware acceptance remain **NOT VERIFIED**.
