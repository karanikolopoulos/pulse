"""`Storage` on files: a local folder, a mounted bucket, or any fsspec URL (e.g. hf://buckets/<user>/<bucket>).

Layout under the root:
    tasks/<poll>.yaml
    tables/personas/<name>.json|csv
    tables/completions/<name>.json|csv
    results/<poll>-<model>.json
"""

from pathlib import Path

import pandas as pd

from pulse.ports import Storage
from pulse.domain.poll import Status, TableKind, PulseConfig, PulseResults
from pulse.adapters.storage.files import Files
from pulse.adapters.storage.polls import PollRepository
from pulse.adapters.storage.tables import FOLDERS, TableRepository
from pulse.adapters.storage.results import ResultRepository


class FileStorage(Storage):
    """The port, as three repositories sharing one `Files`: each loads its folder once and writes through."""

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
        return self._polls.save(poll)

    def delete_poll(self, name: str) -> Status:
        return self._polls.delete(name)

    # personas and completions tables
    def table_names(self, kind: TableKind) -> list[str]:
        return self._tables[kind].names()

    def get_table(self, kind: TableKind, name: str) -> pd.DataFrame:
        return self._tables[kind].get(name)

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status:
        return self._tables[kind].add(name, df)

    def update_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status:
        return self._tables[kind].update(name, df)

    def delete_table(self, kind: TableKind, name: str) -> Status:
        return self._tables[kind].delete(name)

    # results
    def results(self) -> list[PulseResults]:
        return self._results.all()

    def save_results(self, results: PulseResults) -> None:
        self._results.save(results)
