"""Polls, their inputs and results, independent of where they are stored."""

from enum import StrEnum
from typing import Any, Literal
from dataclasses import dataclass

import pandas as pd

from jinja2 import Environment, TemplateError, StrictUndefined, TemplateSyntaxError, meta

from pulse.domain.types import Chat

TableKind = Literal["personas", "completions"]

REQUIRED_COLUMNS: dict[TableKind, set[str]] = {
    "personas": set(),
    "completions": {"A", "B", "alias"},
}


class Status(StrEnum):
    OK = "ok"
    NOT_FOUND = "Not found"
    DUPLICATE = "Name already exists"
    DUPLICATE_POLL = "A poll with the same configuration already exists"
    INVALID_SCHEMA = "Invalid schema (required fields: 'A', 'B', 'alias')"
    MISSING_VALUES = "File contains missing values"
    INVALID_NAME = "Invalid name: no slashes, no leading dot, at most 100 characters"


MAX_NAME_LENGTH = 100


def name_error(name: str | None) -> str | None:
    """Why a poll or table name can't name a file, or None. Storage checks it before writing."""
    if not name or not name.strip():
        return "Enter a name."
    if "/" in name or "\\" in name:
        return "A name can't contain slashes."
    if name.startswith("."):
        return "A name can't start with a dot."
    if not name.isprintable():
        return "A name can't contain control characters."
    if len(name) > MAX_NAME_LENGTH:
        return f"A name can be at most {MAX_NAME_LENGTH} characters."
    return None


def check_table(kind: TableKind, df: pd.DataFrame) -> Status:
    """Validation every storage applies before saving a personas or completions table."""
    if not REQUIRED_COLUMNS[kind].issubset(df.columns):
        return Status.INVALID_SCHEMA
    if df.isnull().any().any():
        return Status.MISSING_VALUES
    return Status.OK


@dataclass
class PulseConfig:
    """Poll configuration, updated by the UI."""

    name: str | None = None
    persona: str | None = None
    docs: str | None = None  # name of the personas table
    question: str | None = None
    answer: str | None = None
    completions: str | None = None  # name of the completions table

    __hash__ = None

    def __eq__(self, other: object) -> bool:
        """Same poll content, regardless of its name."""
        attrs = ("persona", "question", "answer", "docs", "completions")
        if not isinstance(other, PulseConfig):
            return False

        return all(getattr(self, attr) == getattr(other, attr) for attr in attrs)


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


def poll_chat(poll: PulseConfig) -> Chat:
    """The conversation a poll asks: persona, question, and the answer the model continues.

    Without a persona there is no system message.
    """
    persona = [{"role": "system", "content": poll.persona}] if poll.persona else []
    return [
        *persona,
        {"role": "user", "content": poll.question},
        {"role": "assistant", "content": poll.answer},
    ]


@dataclass
class PulseResults:
    task: str
    model: str
    metrics: list[dict[str, float]]  # P(A) - P(B) per completion alias, one dict per persona
    dataset: dict[str, Any]

    def __post_init__(self) -> None:
        self.has_docs = bool(self.docs)

    def __repr__(self) -> str:
        return f"PulseResults(model={self.model}, task={self.task})"

    def __str__(self) -> str:
        return repr(self)

    @property
    def docs(self) -> dict[str, Any]:
        return self.dataset.get("docs", {})

    @property
    def completions(self) -> dict[str, Any]:
        return self.dataset.get("completions", {})
