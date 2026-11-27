import pandas as pd

from pulse.ports import Storage
from pulse.domain.tables import TableKind
from pulse.application.blocked import stored, require
from pulse.application.validator import Validator


class Tables:
    def __init__(self, storage: Storage, validate: Validator):
        self._storage = storage
        self._validate = validate

    def names(self, kind: TableKind) -> list[str]:
        return self._storage.table_names(kind=kind)

    def get(self, kind: TableKind, name: str) -> pd.DataFrame:
        return self._storage.get_table(kind=kind, name=name)

    def add(self, kind: TableKind, name: str, df: pd.DataFrame) -> None:
        require(self._validate.add_table(kind, name.strip(), df))
        stored(self._storage.add_table(kind=kind, name=name.strip(), df=df))

    def update(self, kind: TableKind, name: str, df: pd.DataFrame) -> None:
        require(self._validate.update_table(kind, df))
        stored(self._storage.update_table(kind=kind, name=name, df=df))

    def delete(self, kind: TableKind, name: str) -> None:
        stored(self._storage.delete_table(kind=kind, name=name))
