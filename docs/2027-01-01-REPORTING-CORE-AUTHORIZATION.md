# Human authorization record: unified activity reporting prototype

- Date: 2027-01-01
- Scope: additive, provider-neutral activity journal prototype for shared agent,
  tool, and service reporting.
- Authorization: granted by the project owner in the conversation on 2027-01-01.
- Branch: `work/unified-activity-reporting-2027-01-01`
- Base: repository `main` at the time of branch creation.

## Boundaries

1. This authorization covers a passive reporting library, CLI, documentation,
   and regression tests only.
2. It does not authorize a new autonomous agent, scheduler, daemon, polling
   service, system-wide privileged monitor, or silent telemetry.
3. It does not authorize wiring an unbenchmarked capability into live API or
   dashboard request paths.
4. It does not authorize modifying or replacing the user's local canonical
   `simorgh.db`; the validated FTS trial remains a separate staged artifact.
5. It does not authorize merging this branch into `main` or deploying the code.
6. Reports must distinguish observed events from missing coverage. Absence of an
   event is not proof that no activity occurred.

## Verification status

The branch implementation and regression tests are a prototype. Compatibility
with sub-1-GiB systems, oldest supported Python, real Qwen/Hama runtime adapters,
and complete OS-level activity coverage remain `NOT VERIFIED` until measured on
the target systems and integrated at their actual execution boundaries.
