"""Deterministic checks before PULSE acts: each group yields clauses, and the UI shows the first failing error.

Groups live in the module of their subject; this package only re-exports them.
"""

from pulse.domain.guards.base import Clause, Guards, Severity, ClauseCode, first_error
from pulse.domain.guards.poll import RunGuards, PollGuards
from pulse.domain.guards.tables import TableGuards
from pulse.domain.guards.prompts import valid_templates
from pulse.domain.guards.connection import ConnectionGuards
from pulse.domain.guards.inspection import ExploreGuards, RankingGuards

__all__ = [
    "Clause",
    "ClauseCode",
    "ConnectionGuards",
    "ExploreGuards",
    "Guards",
    "PollGuards",
    "RankingGuards",
    "RunGuards",
    "Severity",
    "TableGuards",
    "first_error",
    "valid_templates",
]
