# SIMORGH Unified Activity Reporting Core (prototype)

**Status:** additive prototype on an isolated branch. Not wired into live API paths.

## Purpose

Provide one small, provider-neutral event contract so SIMORGH agents (for example
Qwen, Hama, local workers), tools, and services can emit activity and approval
records into one local report. The journal is passive: it records events emitted
by instrumented components. It does not independently execute, authorize, or
observe every operating-system action.

## Resource profile

- Python standard library only; no GPU, model, web service, database server, or
  third-party package is required.
- Append-only JSON Lines; one event is read/written at a time.
- No resident daemon, scheduler, polling loop, or background worker.
- Per-user storage defaults to `~/.local/state/simorgh/activity.jsonl`.
- The journal and lock file are created with owner-only permissions where the
  filesystem supports POSIX permissions.
- Critical approval and terminal action events are fsynced by default.

This design is intended to be usable on CPU-only and low-memory Linux machines.
A sub-1-GiB hardware claim is **not verified** until the target device runs the
resource benchmark and integration tests. The reporting core itself does not
load a model or allocate a large in-memory index.

## Common event envelope

Each record includes:

- schema version, unique event id, UTC timestamp, monotonic journal sequence;
- actor id, actor kind, actor name, provider, and version;
- event type and action id/name/target/risk/state;
- approval state and approver identity assertion;
- run id, trace id, and parent event id;
- summary, evidence references, bounded resource metadata;
- privacy classification and an explicit marker that content payloads are not stored;
- previous hash and SHA-256 event hash.

The append-only journal is hash chained. `verify` checks the full chain and fails
closed when the journal is corrupt. Hash chaining detects accidental or
unauthorized modification relative to the stored chain; it does not authenticate
who wrote an event, prevent a privileged local user from replacing the entire
journal, or make a self-declared actor identity cryptographically trustworthy.

## Lifecycle vocabulary

Recommended event sequence for a governed action:

`action.proposed -> approval.requested -> approval.granted/approval.denied -> action.started -> action.completed/action.failed -> action.verified/action.rolled_back`

Not every event is mandatory for every low-risk observation. A proposal is not
an execution, and an approval event is not proof that the approved action ran.
The existing `core/orchestration` Governance and ExecutionBoundary remain the
authority for permission decisions. The reporting module is not an authorization
replacement and must never be used to bypass them.

## Cross-agent integration

All providers use the same adapter; provider names are metadata, not code paths.

```python
from core.observability import Journal, Reporter

reporter = Reporter(
    Journal(),
    actor_id="agent:qwen-main",
    actor_kind="agent",
    actor_name="Qwen",
    provider="qwen",
)

reporter.proposed("run-42:step-1", "inspect-source", "workspace://simorgh", "low")
reporter.started("run-42:step-1", "inspect-source", "workspace://simorgh")
reporter.completed("run-42:step-1", "inspection completed", evidence_refs=[
    {"ref": "artifact://audit-42", "sha256": "<artifact-sha256>"}
])
```

A Hama adapter uses the same API with `actor_name="Hama"` and an appropriate
provider id. Non-Python agents can send one JSON object to the CLI:

```bash
printf '%s\\n' '{"event_type":"observation","actor":{"id":"agent:hama","kind":"agent","name":"Hama","provider":"hama"},"summary":"health check complete"}' \\
  | python3 -m core.observability.cli emit-json
```

Do not place passwords, API keys, cookies, raw prompts, private user content,
or full command output into event metadata. Store separately governed evidence
artifacts and record only an access-controlled reference plus hash.

## Unified report commands

```bash
python3 -m core.observability.cli verify
python3 -m core.observability.cli summary
python3 -m core.observability.cli tail --limit 50
python3 -m core.observability.cli tail --actor-id agent:qwen-main --limit 50
python3 -m core.observability.cli tail --event-type approval.granted --limit 100
python3 -m core.observability.cli tail --action-id run-42:step-1 --limit 100
```

Use `SIMORGH_EVENT_LOG=/path/to/activity.jsonl` or `--log` to select a journal.
Every agent on the same host can share the same path. Cross-machine reports
require an explicit export/import or synchronization policy; no network sync is
performed by this prototype.

Each integration should periodically emit a `source.coverage` event using
`Reporter.source_coverage(...)`. The summary reports the latest declared status
per source id so that an absent agent can be distinguished from a registered
but not-integrated source. These declarations are still self-reported; they are
not proof that every path in a provider or host is instrumented.

## Coverage and limits

A missing event does **not** prove that no action occurred. The system can report
only activity from integrated event sources. Full host-wide process, filesystem,
network, and kernel audit coverage is a separate optional integration and may
require operating-system privileges. It is intentionally not enabled by this
lightweight core.

Integration status must be tracked per source, for example:

- `instrumented`: adapter emits lifecycle events and tests cover it;
- `partial`: only selected actions emit events;
- `not_available`: source cannot expose lifecycle details;
- `not_integrated`: no adapter installed.

Never present the report as "all system activity" until the coverage inventory
proves every claimed source is instrumented. Never install root-level monitoring
or capture user content silently.

## Change boundary

This prototype is additive and does not modify `core/engine/memory_graph.py`,
`core/orchestration/runtime.py`, live API routes, dashboard, canonical databases,
systemd services, or model services. The FTS Sandbox remains a separate validated
artifact. Applying its repair to a local canonical database requires a fresh
local hash check, a consistent backup, writer shutdown, atomic replacement, and
post-apply verification. This repository branch cannot modify the user's local
filesystem or database.

## Verification

Run:

```bash
python3 -m pytest -q tests/test_observability_journal.py
python3 -m core.observability.cli verify
python3 scripts/bench_observability.py --events 2000
```

The benchmark uses a temporary directory and removes its generated test data
when it exits. A production claim requires tests on the project's oldest
supported Python and on a real low-memory CPU-only target. The implementation
must remain a passive library until those checks pass and the owner authorizes
integration points.
