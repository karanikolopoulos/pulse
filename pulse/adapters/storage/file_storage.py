import logging

from pathlib import Path

import pandas as pd

from pulse.ports import Storage
from pulse.domain.poll import Status, PulseConfig, PulseResults
from pulse.domain.tables import TableKind
from pulse.adapters.storage.files import Files
from pulse.adapters.storage.polls import PollRepository
from pulse.adapters.storage.tables import FOLDERS, TableRepository
from pulse.adapters.storage.results import ResultRepository

_LOGGER = logging.getLogger(__name__)


class FileStorage(Storage):
    """`Storage` on files, as three repositories sharing one `Files`.

    Each repository loads its folder once and writes changes through.

    Layout:
        tasks/<poll>.yaml
        tables/personas/<name>.json|csv
        tables/completions/<name>.json|csv
        results/<poll>-<model>.json
    """

    def __init__(self, root: str | Path):
        files = Files(root)
        self._polls = PollRepository(files)
        self._tables = {kind: TableRepository(files, kind) for kind in FOLDERS}
        self._results = ResultRepository(files)

    # polls
    def poll_names(self) -> list[str]:
        return self._polls.names()

    def get_poll(self, name: str) -> PulseConfig:
        return self._polls.get(name)

    def save_poll(self, poll: PulseConfig) -> Status:
        return _logged(self._polls.save(poll), "Saved poll %r", poll.name)

    def delete_poll(self, name: str) -> Status:
        return _logged(self._polls.delete(name), "Deleted poll %r", name)

    # personas and completions tables
    def table_names(self, kind: TableKind) -> list[str]:
        return self._tables[kind].names()

    def get_table(self, kind: TableKind, name: str) -> pd.DataFrame:
        return self._tables[kind].get(name)

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status:
        return _logged(self._tables[kind].add(name, df), "Created %s table %r", kind, name)

    def update_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status:
        return _logged(self._tables[kind].update(name, df), "Updated %s table %r", kind, name)

    def delete_table(self, kind: TableKind, name: str) -> Status:
        return _logged(self._tables[kind].delete(name), "Deleted %s table %r", kind, name)

    # results
    def results(self) -> list[PulseResults]:
        return self._results.all()

    def save_results(self, results: PulseResults) -> None:
        self._results.save(results)
        _LOGGER.info("Saved results of poll %r on %s", results.task, results.model)

    def delete_results(self, task: str, model: str) -> Status:
        return _logged(self._results.delete(task, model), "Deleted results of poll %r on %s", task, model)


def _logged(status: Status, msg: str, *args: object) -> Status:
    """Logs `msg` when `status` is OK, and returns `status`."""
    if status is Status.OK:
        _LOGGER.info(msg, *args)
    return status
