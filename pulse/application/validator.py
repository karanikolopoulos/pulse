"""Evaluates the domain guards against the current state: the session's connection and what storage holds now.

The only application module that knows the guards; each method returns the first failing clause, or None.
"""

import pandas as pd

from pulse.ports import Storage
from pulse.domain.poll import TableKind, PulseConfig
from pulse.domain.guards import (
    Clause,
    RunGuards,
    PollGuards,
    TableGuards,
    ExploreGuards,
    RankingGuards,
    SummaryGuards,
    NewTableGuards,
    SavedPollGuards,
    TableDataGuards,
    ConnectionGuards,
    first_error,
)
from pulse.application.connection import ModelConnection


class Validator:
    def __init__(self, storage: Storage, connection: ModelConnection):
        self._storage = storage
        self._connection = connection

    def connection(self) -> Clause | None:
        return first_error(self._connection_guards())

    def save(self, poll: PulseConfig) -> Clause | None:
        """Includes "no changes" when the poll overwrites a saved one with the same content."""
        groups = [PollGuards(poll)]
        if poll.name in self._storage.poll_names():
            groups.append(SavedPollGuards(poll, self._storage.get_poll(poll.name)))
        return first_error(*groups)

    def unsaved_changes(self, name: str, draft: PulseConfig) -> Clause | None:
        """A warning, not a block: running uses the saved poll, not the form."""
        if name not in self._storage.poll_names():
            return None
        clause = SavedPollGuards(draft, self._storage.get_poll(name)).in_sync
        return None if clause.ok else clause

    def summarize(self, aliases: list[str] | None) -> Clause | None:
        return first_error(SummaryGuards(aliases))

    def run(self, name: str | None) -> Clause | None:
        saved = name in self._storage.poll_names()
        poll = self._storage.get_poll(name) if saved else PulseConfig()
        selected = RunGuards(poll, selected_poll=name if saved else None)
        return first_error(self._connection_guards(), selected, self.tables_of(poll))

    def rank(self, poll: PulseConfig) -> Clause | None:
        return first_error(self._connection_guards(), RankingGuards(poll), [self.tables_of(poll).completions_exist])

    def explore(self, poll: PulseConfig) -> Clause | None:
        return first_error(self._connection_guards(), ExploreGuards(poll))

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Clause | None:
        existing = self._storage.table_names(kind=kind)
        return first_error(NewTableGuards(kind=kind, name=name, df=df, existing=existing))

    def update_table(self, kind: TableKind, df: pd.DataFrame) -> Clause | None:
        return first_error(TableDataGuards(kind=kind, df=df))

    def tables_of(self, poll: PulseConfig) -> TableGuards:
        """The poll's tables exist now: another session may have deleted them since it was loaded."""
        return TableGuards(
            poll=poll,
            personas=self._storage.table_names(kind="personas"),
            completions=self._storage.table_names(kind="completions"),
        )

    def _connection_guards(self) -> ConnectionGuards:
        model = self._connection.model
        return ConnectionGuards(
            connected=self._connection.is_connected,
            model=model.model if model else None,
            chat_template=model is not None and model.has_chat_template,
        )
