"""The building blocks: a clause is one check, a group yields clauses in priority order."""

from abc import ABC, abstractmethod
from typing import Literal, NamedTuple
from itertools import chain
from collections.abc import Iterable, Iterator

Severity = Literal["error", "warning"]
ClauseCode = Literal[
    "NOT_CONNECTED",
    "NO_MODEL",
    "NO_CHAT_TEMPLATE",
    "INCOMPLETE_PROMPTS",
    "PLACEHOLDER_WITHOUT_PERSONAS",
    "PERSONAS_WITHOUT_PLACEHOLDER",
    "NO_COMPLETIONS",
    "NO_POLL_SELECTED",
    "PROMPT_TEMPLATE",
    "INVALID_TEMPLATE",
    "PERSONAS_NOT_FOUND",
    "COMPLETIONS_NOT_FOUND",
    "INVALID_NAME",
    "INVALID_TABLE",
    "TABLE_EXISTS",
    "NO_CHANGES",
    "UNSAVED_CHANGES",
    "NO_COMPLETIONS_SELECTED",
    "STORAGE_REFUSED",
]


class Clause(NamedTuple):
    ok: bool
    code: ClauseCode
    msg: str
    severity: Severity = "error"


class Guards(ABC):
    """A group of clauses about one thing.

    `__iter__` yields every clause property, in priority order: the UI reports the first failing error.
    """

    @abstractmethod
    def __iter__(self) -> Iterator[Clause]: ...

    @property
    def passes(self) -> bool:
        """No error fails; warnings don't block."""
        return not self.errors

    @property
    def errors(self) -> list[Clause]:
        return [clause for clause in self if not clause.ok and clause.severity == "error"]

    @property
    def warnings(self) -> list[Clause]:
        return [clause for clause in self if not clause.ok and clause.severity == "warning"]


def first_error(*groups: Iterable[Clause]) -> Clause | None:
    """The first failing error across groups, in order."""
    return next((clause for clause in chain(*groups) if not clause.ok and clause.severity == "error"), None)
