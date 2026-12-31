"""Lightweight, provider-neutral activity reporting for SIMORGH.

The package is deliberately passive: it records events emitted by integrated
components. It does not monitor the operating system, execute tools, or grant
permissions by itself.
"""

from .journal import (
    DEFAULT_LOG_PATH,
    IntegrityError,
    Journal,
    Reporter,
    ReportingError,
)
from .orchestration import record_change_proposal, record_evidence, record_run_transition

__all__ = [
    "DEFAULT_LOG_PATH",
    "IntegrityError",
    "Journal",
    "Reporter",
    "ReportingError",
    "record_change_proposal",
    "record_evidence",
    "record_run_transition",
]
