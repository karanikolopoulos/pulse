import pandas as pd

from pulse.ports import Storage
from pulse.domain.poll import TableKind, PollTables, PulseConfig
from pulse.domain.guards import (
    Clause,
    RunGuards,
    SaveGuards,
    TableGuards,
    StoredTables,
    ExploreGuards,
    RankingGuards,
    SummaryGuards,
    NewTableGuards,
    ConnectionState,
    TableDataGuards,
    ConnectionGuards,
    UnsavedChangesGuards,
)
from pulse.application.connection import ModelConnection


class Validator:
    def __init__(self, storage: Storage, connection: ModelConnection):
        self._storage = storage
        self._connection = connection

    def connection(self) -> Clause | None:
        return ConnectionGuards(self._connection_state()).first_error

    def save(self, poll: PulseConfig) -> Clause | None:
        """Includes "no changes" when the poll overwrites a saved one with the same content."""
        return SaveGuards(poll, saved=self._saved(poll.name)).first_error

    def unsaved_changes(self, name: str, draft: PulseConfig) -> Clause | None:
        """A warning, not a block: running uses the saved poll, not the form."""
        return UnsavedChangesGuards(draft, saved=self._saved(name)).first_warning

    def run(self, name: str | None) -> Clause | None:
        return RunGuards(self._connection_state(), poll=self._saved(name), stored=self._stored()).first_error

    def rank(self, poll: PulseConfig) -> Clause | None:
        return RankingGuards(self._connection_state(), poll, stored=self._stored()).first_error

    def explore(self, poll: PulseConfig) -> Clause | None:
        return ExploreGuards(self._connection_state(), poll).first_error

    def summarize(self, aliases: list[str] | None) -> Clause | None:
        return SummaryGuards(aliases).first_error

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Clause | None:
        existing = self._storage.table_names(kind=kind)
        return NewTableGuards(kind=kind, name=name, df=df, existing=existing).first_error

    def update_table(self, kind: TableKind, df: pd.DataFrame) -> Clause | None:
        return TableDataGuards(kind=kind, df=df).first_error

    def existing_tables(self, poll: PulseConfig) -> tuple[PollTables, list[Clause]]:
        """The poll's tables that exist now, and why the others don't: another session may have deleted them."""
        guards = TableGuards(poll, self._stored())
        return guards.found, guards.errors

    # the facts the guards check
    def _connection_state(self) -> ConnectionState:
        model = self._connection.model
        return ConnectionState(
            connected=self._connection.is_connected,
            model=model.model if model else None,
            chat_template=model is not None and model.has_chat_template,
        )

    def _saved(self, name: str | None) -> PulseConfig | None:
        """The saved poll with this name, if any."""
        return self._storage.get_poll(name) if name in self._storage.poll_names() else None

    def _stored(self) -> StoredTables:
        return StoredTables(
            personas=self._storage.table_names(kind="personas"),
            completions=self._storage.table_names(kind="completions"),
        )
