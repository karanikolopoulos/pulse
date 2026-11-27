"""Personas or completions tables, one JSON or CSV file each under tables/<kind>/."""

import logging

import pandas as pd

from pulse.domain.poll import Status
from pulse.domain.guards import NameGuards, TableDataGuards
from pulse.domain.tables import TABLE_FORMATS, TableKind
from pulse.adapters.storage.files import Files, stem

_LOGGER = logging.getLogger(__name__)

FOLDERS: dict[TableKind, str] = {
    "personas": "tables/personas",
    "completions": "tables/completions",
}


class TableRepository:
    """The tables of one kind. A table keeps its file, so an edited CSV stays a CSV."""

    def __init__(self, files: Files, kind: TableKind):
        self.files, self.kind = files, kind
        self._tables: dict[str, tuple[str, pd.DataFrame]] = {}
        for path in files.glob(FOLDERS[kind], *(f"*.{ext}" for ext in TABLE_FORMATS)):
            df = files.read_table(path)
            if not (content := TableDataGuards(kind, df)).passes:
                _LOGGER.warning("Skipping %s: %s", path, content.errors[0].msg)
                continue
            self._tables[stem(path)] = (path, df)

    def names(self) -> list[str]:
        return list(self._tables)

    def get(self, name: str) -> pd.DataFrame:
        _, df = self._tables[name]
        return df

    def add(self, name: str, df: pd.DataFrame) -> Status:
        if not NameGuards(name).passes:
            return Status.INVALID_NAME
        if name in self._tables:
            return Status.DUPLICATE
        return self._put(name, self.files.path(FOLDERS[self.kind], f"{name}.json"), df)

    def update(self, name: str, df: pd.DataFrame) -> Status:
        if name not in self._tables:
            return Status.NOT_FOUND
        path, _ = self._tables[name]
        return self._put(name, path, df)

    def delete(self, name: str) -> Status:
        if name not in self._tables:
            return Status.NOT_FOUND

        path, _ = self._tables.pop(name)
        self.files.remove(path)
        return Status.OK

    def _put(self, name: str, path: str, df: pd.DataFrame) -> Status:
        if not TableDataGuards(self.kind, df).passes:
            return Status.INVALID_TABLE

        self.files.write_table(path, df)
        self._tables[name] = (path, df)
        return Status.OK
