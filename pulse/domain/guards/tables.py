"""Personas and completions tables: their content, new ones, and the ones a poll refers to."""

from dataclasses import dataclass
from collections.abc import Iterable, Iterator

import pandas as pd

from pulse.domain.poll import REQUIRED_COLUMNS, TableKind, PulseConfig
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.names import NameGuards


@dataclass(frozen=True)
class TableGuards(Guards):
    """The personas and completions tables a poll refers to exist."""

    poll: PulseConfig
    personas: Iterable[str]
    completions: Iterable[str]

    @property
    def personas_exist(self) -> Clause:
        name = self.poll.tables.personas
        return Clause(
            ok=not name or name in self.personas,
            code="PERSONAS_NOT_FOUND",
            msg=f"Persona file '{name}' not found.",
        )

    @property
    def completions_exist(self) -> Clause:
        name = self.poll.tables.completions
        return Clause(
            ok=name in self.completions,
            code="COMPLETIONS_NOT_FOUND",
            msg=f"Completions file '{name}' not found.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield self.personas_exist
        yield self.completions_exist


@dataclass(frozen=True)
class TableDataGuards(Guards):
    """A table's content can be saved: columns, the required ones for its kind, rows, no missing values."""

    kind: TableKind
    df: pd.DataFrame

    @property
    def has_columns(self) -> Clause:
        return Clause(ok=len(self.df.columns) > 0, code="INVALID_TABLE", msg="Add at least one column.")

    @property
    def has_required_columns(self) -> Clause:
        missing = sorted(REQUIRED_COLUMNS[self.kind] - set(self.df.columns))
        return Clause(ok=not missing, code="INVALID_TABLE", msg=f"Missing required columns: {', '.join(missing)}.")

    @property
    def has_rows(self) -> Clause:
        return Clause(ok=not self.df.empty, code="INVALID_TABLE", msg="Add at least one row.")

    @property
    def no_missing_values(self) -> Clause:
        return Clause(ok=not self.df.isnull().any().any(), code="INVALID_TABLE", msg="Fill in every cell.")

    def __iter__(self) -> Iterator[Clause]:
        yield self.has_columns
        yield self.has_required_columns
        yield self.has_rows
        yield self.no_missing_values


@dataclass(frozen=True)
class NewTableGuards(Guards):
    """A new table: a valid, unused name and valid content."""

    kind: TableKind
    name: str | None
    df: pd.DataFrame
    existing: Iterable[str]

    @property
    def is_new(self) -> Clause:
        return Clause(
            ok=(self.name or "").casefold() not in {name.casefold() for name in self.existing},
            code="TABLE_EXISTS",
            msg=f"{self.kind.capitalize()} '{self.name}' already exists.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield from NameGuards(self.name)
        yield self.is_new
        yield from TableDataGuards(self.kind, self.df)
