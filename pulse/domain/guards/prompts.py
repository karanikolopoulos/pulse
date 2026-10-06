"""Clauses about the prompt text itself, shared by the poll and inspector guards."""

from pulse.domain.poll import PulseConfig, template_error
from pulse.domain.guards.base import Clause


def valid_templates(poll: PulseConfig) -> Clause:
    """Persona, question and answer parse as Jinja, so nothing downstream raises on them."""
    errors = [
        f"{name}: {error.rstrip('.')}"
        for name in ("persona", "question", "answer")
        if (error := template_error(getattr(poll, name)))
    ]
    return Clause(ok=not errors, code="INVALID_TEMPLATE", msg=f"Invalid template ({'; '.join(errors)}).")
