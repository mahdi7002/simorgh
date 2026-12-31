"""Thin bridge from existing SIMORGH orchestration objects to the journal.

Call these helpers from lifecycle boundaries; importing this module does not
patch or replace RunCoordinator and does not execute proposals.
"""
from __future__ import annotations

from typing import Any, Optional

from .journal import Reporter


def record_run_transition(
    reporter: Reporter,
    run_id: str,
    previous_state: str,
    next_state: str,
    *,
    trace_id: Optional[str] = None,
    summary: str = "",
) -> dict:
    return reporter.record(
        "run.transitioned",
        run_id=run_id,
        trace_id=trace_id,
        state=next_state,
        summary=summary,
        attributes={"previous_state": previous_state, "next_state": next_state},
    )


def record_change_proposal(reporter: Reporter, proposal: Any, run_id: Optional[str] = None) -> dict:
    """Record a core.orchestration.ChangeProposal without executing it."""
    action = getattr(proposal, "action", None)
    risk = getattr(proposal, "risk", None)
    action_value = getattr(action, "value", action)
    risk_value = getattr(risk, "value", risk)
    proposal_id = str(getattr(proposal, "proposal_id"))
    return reporter.record(
        "action.proposed",
        action_id=proposal_id,
        action_name=str(getattr(proposal, "summary", "proposal")),
        target_ref=str(getattr(proposal, "target", "")),
        risk=str(risk_value or "unknown"),
        state="proposed",
        summary="proposal recorded; no execution implied",
        approval_state="pending",
        run_id=run_id,
        attributes={"action_kind": str(action_value or "unknown")},
    )


def record_evidence(
    reporter: Reporter,
    run_id: str,
    source_ref: str,
    *,
    sha256: Optional[str] = None,
    verification: str = "not_verified",
    summary: str = "",
) -> dict:
    evidence = {"ref": source_ref, "verification": verification}
    if sha256:
        evidence["sha256"] = sha256
    return reporter.record(
        "evidence.attached",
        run_id=run_id,
        summary=summary,
        evidence_refs=[evidence],
        state=verification,
    )
