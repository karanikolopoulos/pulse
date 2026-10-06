"""The facade: PULSE's use cases for one session.

Each use case has a check, which returns the first failing guard for the UI to show, and an action,
which runs the same check and raises `Blocked` if it fails. The checks live in `Validator`.
A write that storage refuses (e.g. a table another session deleted) raises `Blocked` too; actions return no `Status`.
"""

from dataclasses import replace
from collections.abc import Callable

import pandas as pd

from pulse.ports import Storage, ChatModel, ModelServer
from pulse.domain.poll import Status, TableKind, PulseConfig, PulseResults, poll_chat
from pulse.domain.guards import Clause
from pulse.services.polling import run_poll
from pulse.services.ranking import MIN_P, V_PCT, Ranker
from pulse.services.results import PollSummary, summarize
from pulse.services.explorer import next_token_table
from pulse.application.validator import Validator
from pulse.application.connection import ModelConnection


class Blocked(Exception):
    """A use case was called although its guards fail."""

    def __init__(self, clause: Clause):
        super().__init__(clause.msg)
        self.clause = clause


class Pulse:
    def __init__(self, storage: Storage, connect: Callable[[str, str | None], ModelServer]):
        self._storage = storage
        self._connection = ModelConnection(connect)
        self._ranker: Ranker | None = None  # the last ranking; ranking the same poll again is instant
        self.validate = Validator(storage, self._connection)

    # connection
    def connect(self, url: str, token: str | None = None) -> None:
        self._connection.connect(url, token)

    def models(self) -> list[str]:
        return self._connection.models()

    def use_model(self, model: str) -> ChatModel:
        return self._connection.use_model(model)

    @property
    def model(self) -> ChatModel | None:
        return self._connection.model

    @property
    def is_connected(self) -> bool:
        return self._connection.is_connected

    def check_connection(self) -> Clause | None:
        return self.validate.connection()

    # catalogue: polls, personas and completions tables, results
    def polls(self) -> list[str]:
        return self._storage.poll_names()

    def load_poll(self, name: str) -> tuple[PulseConfig, list[Clause]]:
        """The saved poll, with references to missing tables cleared, and what was missing."""
        poll = self._storage.get_poll(name)
        tables = self.validate.tables_of(poll)
        poll = replace(
            poll,
            docs=poll.docs if tables.personas_exist.ok else None,
            completions=poll.completions if tables.completions_exist.ok else None,
        )
        return poll, tables.errors

    def delete_poll(self, name: str) -> None:
        self._stored(self._storage.delete_poll(name))

    def tables(self, kind: TableKind) -> list[str]:
        return self._storage.table_names(kind=kind)

    def table(self, kind: TableKind, name: str) -> pd.DataFrame:
        return self._storage.get_table(kind=kind, name=name)

    def check_add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Clause | None:
        return self.validate.add_table(kind, name.strip(), df)

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> None:
        self._require(self.check_add_table(kind, name, df))
        self._stored(self._storage.add_table(kind=kind, name=name.strip(), df=df))

    def check_update_table(self, kind: TableKind, df: pd.DataFrame) -> Clause | None:
        return self.validate.update_table(kind, df)

    def update_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> None:
        self._require(self.check_update_table(kind, df))
        self._stored(self._storage.update_table(kind=kind, name=name, df=df))

    def delete_table(self, kind: TableKind, name: str) -> None:
        self._stored(self._storage.delete_table(kind=kind, name=name))

    def results(self) -> list[PulseResults]:
        return self._storage.results()

    def check_summarize(self, aliases: list[str] | None) -> Clause | None:
        return self.validate.summarize(aliases)

    def summarize(self, task: str, model: str, aliases: list[str] | None = None) -> PollSummary:
        """The saved run of `task` with `model`, summarized per persona group."""
        self._require(self.check_summarize(aliases))
        results = next(r for r in self.results() if r.task == task and r.model == model)
        return summarize(results, aliases=aliases)

    # saving
    def check_save(self, poll: PulseConfig) -> Clause | None:
        return self.validate.save(poll)

    def save_poll(self, poll: PulseConfig) -> None:
        poll = replace(poll, name=poll.name.strip() if poll.name else poll.name)
        self._require(self.check_save(poll))
        self._stored(self._storage.save_poll(poll))

    # running a saved poll
    def check_run(self, name: str | None) -> Clause | None:
        return self.validate.run(name)

    def unsaved_changes(self, name: str, draft: PulseConfig) -> Clause | None:
        """A warning before running `name` while the form differs from it."""
        return self.validate.unsaved_changes(name, draft)

    def run_poll(self, name: str) -> PulseResults:
        self._require(self.check_run(name))
        return run_poll(runner=self.model, storage=self._storage, poll_name=name)

    # completion analysis of one persona
    def check_ranking(self, poll: PulseConfig) -> Clause | None:
        return self.validate.rank(poll)

    def ranker(self, poll: PulseConfig, v_pct: float = V_PCT, min_p: float = MIN_P) -> Ranker:
        self._require(self.check_ranking(poll))
        completions = self._storage.get_table(kind="completions", name=poll.completions).to_dict(orient="list")
        ranker = Ranker(
            model=self.model,
            chat=poll_chat(poll),
            group_a=completions["A"],
            group_b=completions["B"],
            v_pct=v_pct,
            min_p=min_p,
        )
        if ranker != self._ranker:  # same chat, completions and model: keep the computed one
            self._ranker = ranker
        return self._ranker

    # next-token explorer
    def check_explore(self, poll: PulseConfig) -> Clause | None:
        return self.validate.explore(poll)

    def next_tokens(self, poll: PulseConfig, prefix: str, k: int) -> pd.DataFrame:
        self._require(self.check_explore(poll))
        return next_token_table(model=self.model, chat=poll_chat(poll), prefix=prefix, k=k)

    @staticmethod
    def _require(failure: Clause | None) -> None:
        if failure is not None:
            raise Blocked(failure)

    @staticmethod
    def _stored(status: Status) -> None:
        """Storage refused a write the guards allowed, e.g. a poll with another poll's content."""
        if status != Status.OK:
            raise Blocked(Clause(ok=False, code="STORAGE_REFUSED", msg=status.value))
