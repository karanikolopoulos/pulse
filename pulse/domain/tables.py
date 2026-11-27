from typing import IO, Literal
from collections.abc import Hashable, Iterable

import pandas as pd

TableKind = Literal["personas", "completions"]

REQUIRED_COLUMNS: dict[TableKind, set[str]] = {
    "personas": set(),
    "completions": {"A", "B", "alias"},
}


TABLE_FORMATS = ("csv", "json")  # the files a personas or completions table can be read from


def read_table(name: str, file: IO[str] | IO[bytes]) -> pd.DataFrame:
    return pd.read_csv(file) if name.endswith(".csv") else pd.read_json(file)


def label_column(kind: TableKind, columns: Iterable[Hashable]) -> Hashable | None:
    if kind == "completions":
        return "alias"
    return next(iter(columns), None)  # persona's table first column
