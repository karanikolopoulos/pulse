from typing import NamedTuple
from dataclasses import dataclass
from collections.abc import Iterable, Iterator

import pandas as pd

from pulse.domain.poll import PollTables, PulseConfig
from pulse.domain.tables import REQUIRED_COLUMNS, TableKind, label_column
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.names import NameGuards


class StoredTables(NamedTuple):
    """The tables storage holds, by kind."""

    personas: list[str]
    completions: list[str]


@dataclass(frozen=True)
class TableGuards(Guards):
    """Passes when the tables a poll selects are stored."""

    poll: PulseConfig  # the poll whose tables are checked
    stored: StoredTables  # the tables in storage

    def __iter__(self) -> Iterator[Clause]:
        yield self.personas_exist
        yield self.completions_exist

    @property
    def personas_exist(self) -> Clause:
        name = self.poll.tables.personas
        return Clause(
            ok=not name or name in self.stored.personas,
            code="PERSONAS_NOT_FOUND",
            msg=f"Persona file '{name}' not found.",
        )

    @property
    def completions_exist(self) -> Clause:
        name = self.poll.tables.completions
        return Clause(
            ok=name in self.stored.completions,
            code="COMPLETIONS_NOT_FOUND",
            msg=f"Completions file '{name}' not found.",
        )

    @property
    def found(self) -> PollTables:
        """The poll's table references, without the ones that don't exist."""
        return PollTables(
            personas=self.poll.tables.personas if self.personas_exist.ok else None,
            completions=self.poll.tables.completions if self.completions_exist.ok else None,
        )


@dataclass(frozen=True)
class TableDataGuards(Guards):
    """Passes when a table's content can be saved."""

    kind: TableKind  # personas or completions
    df: pd.DataFrame  # the table's content

    def __iter__(self) -> Iterator[Clause]:
        yield self.has_columns
        yield self.has_required_columns
        yield self.has_rows
        yield self.no_missing_values
        yield self.unique_labels

    @property
    def has_columns(self) -> Clause:
        return Clause(
            ok=len(self.df.columns) > 0,
            code="INVALID_TABLE",
            msg="Add at least one column.",
        )

    @property
    def has_required_columns(self) -> Clause:
        missing = sorted(REQUIRED_COLUMNS[self.kind] - set(self.df.columns))
        return Clause(
            ok=not missing,
            code="INVALID_TABLE",
            msg=f"Missing required columns: {', '.join(missing)}.",
        )

    @property
    def has_rows(self) -> Clause:
        return Clause(
            ok=not self.df.empty,
            code="INVALID_TABLE",
            msg="Add at least one row.",
        )

    @property
    def no_missing_values(self) -> Clause:
        return Clause(
            ok=not self.df.isnull().any().any(),
            code="INVALID_TABLE",
            msg="Fill in every cell.",
        )

    @property
    def unique_labels(self) -> Clause:
        """Results are keyed by each row's label, so two rows with one label would overwrite each other."""
        column = label_column(self.kind, self.df.columns)
        labels = self.df[column] if column in self.df.columns else pd.Series()
        repeated = labels[labels.duplicated()].astype(str).unique()
        return Clause(
            ok=not len(repeated),
            code="INVALID_TABLE",
            msg=f"Each {self.kind[:-1]} needs its own {column}; used more than once: {', '.join(repeated)}.",
        )


@dataclass(frozen=True)
class NewTableGuards(Guards):
    """Passes when a new table can be created."""

    kind: TableKind  # personas or completions
    name: str | None  # the new table's name
    df: pd.DataFrame  # its content
    existing: Iterable[str]  # the names of the stored tables of this kind

    def __iter__(self) -> Iterator[Clause]:
        yield from NameGuards(self.name)
        yield self.is_new
        yield from TableDataGuards(self.kind, self.df)

    @property
    def is_new(self) -> Clause:
        return Clause(
            ok=(self.name or "").casefold() not in {name.casefold() for name in self.existing},
            code="TABLE_EXISTS",
            msg=f"{self.kind.capitalize()} '{self.name}' already exists.",
        )
