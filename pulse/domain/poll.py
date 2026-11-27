from enum import StrEnum
from typing import Any, Self
from dataclasses import field, replace, dataclass

from pulse.domain.types import Chat
from pulse.domain.templates import fill_persona, template_fields


class Status(StrEnum):
    OK = "ok"
    NOT_FOUND = "Not found"
    DUPLICATE = "Name already exists"
    DUPLICATE_POLL = "A poll with the same configuration already exists"
    INVALID_NAME = "Invalid name: no slashes, no leading dot, at most 100 characters"
    INVALID_TABLE = "Invalid table: missing required columns, empty, or with missing values"


@dataclass(frozen=True)
class PollTables:
    personas: str | None = None  # fills the persona template, one poll per row
    completions: str | None = None


@dataclass
class PulseConfig:
    name: str | None = field(default=None, compare=False)
    persona: str | None = None  # system prompt, a template when a personas table fills it
    question: str | None = None
    answer: str | None = None
    tables: PollTables = PollTables()

    @property
    def chat(self) -> Chat:
        persona = [{"role": "system", "content": self.persona}] if self.persona else []
        return [
            *persona,
            {"role": "user", "content": self.question},
            {"role": "assistant", "content": self.answer},
        ]

    def with_persona(self, render: bool, value: str | None) -> Self:
        """The poll as the inspectors send it.

        Args:
            render: Whether to keep the persona.
            value: Fills the persona when it is a template.

        Returns:
            The poll without a persona, with its template filled, or unchanged when there is nothing to fill.
        """
        if not render:
            return replace(self, persona=None)

        fields = template_fields(self.persona)
        if fields and value:
            return replace(self, persona=fill_persona(self.persona, dict.fromkeys(fields, value)))
        return self


@dataclass
class PulseResults:
    task: str
    model: str
    metrics: list[dict[str, float]]  # P(A) - P(B) per completion alias, one dict per persona
    dataset: dict[str, Any]  # the personas and completions tables the run used

    def __post_init__(self) -> None:
        self.has_personas = bool(self.personas)

    def __repr__(self) -> str:
        return f"PulseResults(model={self.model}, task={self.task})"

    def __str__(self) -> str:
        return repr(self)

    @property
    def personas(self) -> dict[str, Any]:
        return self.dataset.get("personas", {})

    @property
    def completions(self) -> dict[str, Any]:
        return self.dataset.get("completions", {})
