# Activity reporting prototype evidence

Date: 2027-01-01
Status: prototype verification only; no production integration claim.

## Executed checks

| Check | Result | Scope |
|---|---|---|
| pytest regression suite | 11 passed | temporary journal files |
| multi-process append | 40/40 records, valid chain | 4 processes × 10 events |
| hash-chain tamper detection | PASS | modified record rejected; next append refused |
| approval event guard | PASS | agent actor cannot emit approval decision through the journal API |
| privacy metadata filter | PASS | secret keys redacted; raw command output fields omitted |
| CLI JSON emitter | PASS | Hama actor emitted and read from the common journal |
| CLI verify/summary/tail | PASS | local temporary journal |
| Python 3.8 grammar parse | PASS | 7 Python source/test/benchmark files; grammar parser only |
| synthetic benchmark | PASS | 2,000 events; 1,788,673 bytes; 0.4251 seconds |
| constrained virtual-memory run | PASS | benchmark completed with a 512 MiB virtual-memory limit |

## Benchmark environment

- Python: 3.13.5
- Platform: Linux 6.18.64 x86_64, glibc 2.41
- Process peak RSS: 96,024 KiB as reported by Linux `ru_maxrss`
- GPU/model dependency: none
- Journal: temporary JSONL file; removed after benchmark
- A separate run with `ulimit -v 524288` completed successfully; this is a 512 MiB virtual-address limit, not a physical-RAM measurement.

## Limits

- The benchmark ran in an isolated Linux container, not on the project owner's
  i5-4460 machine or any sub-1-GiB target.
- Python 3.8 was not executed; only its grammar compatibility was checked.
- No Hama or Qwen production process was connected. The CLI smoke event used a
  declared Hama actor identity; this does not verify an actual provider adapter.
- No OS-wide process, filesystem, network, or kernel event source was installed.
- The event sink is not wired into the live `RunCoordinator`, API, dashboard,
  model lifecycle, package manager, or filesystem mutation boundaries.
- Hash chaining is tamper-evident, not cryptographic writer authentication.

Therefore low-memory deployment, provider integration, host-wide coverage, and
production readiness remain `NOT VERIFIED`.
