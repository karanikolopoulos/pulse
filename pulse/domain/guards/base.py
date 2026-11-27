from abc import ABC, abstractmethod
from typing import Literal, NamedTuple
from collections.abc import Iterator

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
    ok: bool  # whether the check passed
    code: ClauseCode  # which check it is
    msg: str  # what the UI shows when it fails
    severity: Severity = "error"  # an error blocks the action, a warning does not


class Guards(ABC):
    """A group of clauses about one thing.

    `__iter__` yields them in priority order, and the UI reports the first error.
    """

    @abstractmethod
    def __iter__(self) -> Iterator[Clause]: ...

    @property
    def passes(self) -> bool:
        return not self.errors

    @property
    def errors(self) -> list[Clause]:
        return self._failing("error")

    @property
    def warnings(self) -> list[Clause]:
        return self._failing("warning")

    @property
    def first_error(self) -> Clause | None:
        return next(iter(self.errors), None)

    @property
    def first_warning(self) -> Clause | None:
        return next(iter(self.warnings), None)

    def _failing(self, severity: Severity) -> list[Clause]:
        return [clause for clause in self if not clause.ok and clause.severity == severity]
