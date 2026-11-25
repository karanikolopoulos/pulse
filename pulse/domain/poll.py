"""Polls, their inputs and results, independent of where they are stored."""

from enum import StrEnum
from typing import IO, Any, Self, Literal
from dataclasses import field, replace, dataclass
from collections.abc import Hashable, Iterable

import pandas as pd

from jinja2 import Environment, TemplateError, StrictUndefined, TemplateSyntaxError, meta

from pulse.domain.types import Chat

TableKind = Literal["personas", "completions"]

REQUIRED_COLUMNS: dict[TableKind, set[str]] = {
    "personas": set(),
    "completions": {"A", "B", "alias"},
}


TABLE_FORMATS = ("csv", "json")  # the files a personas or completions table can be read from


def read_table(name: str, file: IO[str] | IO[bytes]) -> pd.DataFrame:
    """A table from a CSV or JSON file, by `name`'s extension."""
    return pd.read_csv(file) if name.endswith(".csv") else pd.read_json(file)


def label_column(kind: TableKind, columns: Iterable[Hashable]) -> Hashable | None:
    """The column naming each row of a table: a completion's alias; a persona's first column, e.g. group or state."""
    if kind == "completions":
        return "alias"
    return next(iter(columns), None)


class Status(StrEnum):
    OK = "ok"
    NOT_FOUND = "Not found"
    DUPLICATE = "Name already exists"
    DUPLICATE_POLL = "A poll with the same configuration already exists"
    INVALID_NAME = "Invalid name: no slashes, no leading dot, at most 100 characters"
    INVALID_TABLE = "Invalid table: missing required columns, empty, or with missing values"


@dataclass(frozen=True)
class PollTables:
    """The tables a poll reads, by name."""

    personas: str | None = None  # fills the persona template, one poll per row
    completions: str | None = None


@dataclass
class PulseConfig:
    """A poll: the chat it asks, and the tables it reads.

    Equality compares content, not the name: two polls that ask the same are the same poll.
    """

    name: str | None = field(default=None, compare=False)
    persona: str | None = None  # system prompt; a template when a personas table fills it
    question: str | None = None
    answer: str | None = None
    tables: PollTables = PollTables()

    @property
    def chat(self) -> Chat:
        """The conversation the poll asks: persona, question, and the answer the model continues.

        Without a persona there is no system message.
        """
        persona = [{"role": "system", "content": self.persona}] if self.persona else []
        return [
            *persona,
            {"role": "user", "content": self.question},
            {"role": "assistant", "content": self.answer},
        ]

    def with_persona(self, render: bool, value: str | None) -> Self:
        """The poll as the inspectors send it: no persona unless rendered, and a template filled with `value`.

        A plain persona is kept as is; a template without a value stays unfilled, and the guards report it.
        """
        if not render:
            return replace(self, persona=None)

        fields = template_fields(self.persona)
        if fields and value:
            return replace(self, persona=fill_persona(self.persona, dict.fromkeys(fields, value)))
        return self


# as lm-eval fills a poll's persona for each row of its personas table
_JINJA = Environment(undefined=StrictUndefined, keep_trailing_newline=True)


def template_error(template: str | None) -> str | None:
    """Why a prompt isn't a valid Jinja template, e.g. "unexpected end of template", or None."""
    try:
        _JINJA.parse(template or "")
    except TemplateSyntaxError as error:
        return error.message
    return None


def template_fields(template: str | None) -> list[str]:
    """The columns a prompt template reads, e.g. ["persona"] for "You are {{ persona }}.".

    A broken template has no usable fields; the guards report it.
    """
    if template_error(template):
        return []
    return sorted(meta.find_undeclared_variables(_JINJA.parse(template or "")))


def has_placeholder(template: str | None) -> bool:
    """Whether a prompt is a Jinja template."""
    return bool(template_fields(template))


def fill_persona(template: str, row: dict[str, Any]) -> str:
    """The persona for one row of a personas table; a template that can't be filled is returned as is."""
    try:
        return _JINJA.from_string(template).render(**row)
    except TemplateError:
        return template


@dataclass
class PulseResults:
    task: str
    model: str
    metrics: list[dict[str, float]]  # P(A) - P(B) per completion alias, one dict per persona
    dataset: dict[str, Any]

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
