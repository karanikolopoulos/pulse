from typing import IO, Literal
from collections.abc import Hashable, Iterable

import pandas as pd

TableKind = Literal["personas", "completions"]

REQUIRED_COLUMNS: dict[TableKind, set[str]] = {
    "personas": set(),
    "completions": {"A", "B", "alias"},
}
VOTE_SHARE_COLUMNS = ("A pct", "B pct")  # a personas table's real vote shares, if it has them


TABLE_FORMATS = ("csv", "json")  # the files a personas or completions table can be read from


def _is_csv(name: str) -> bool:
    return name.endswith(".csv")


def read_table(name: str, file: IO[str] | IO[bytes]) -> pd.DataFrame:
    return pd.read_csv(file) if _is_csv(name) else pd.read_json(file)


def table_text(name: str, df: pd.DataFrame) -> str:
    """`df` as the file `name` holds it: CSV, else JSON."""
    return df.to_csv(index=False) if _is_csv(name) else df.to_json(orient="records", indent=4)


def label_column(kind: TableKind, columns: Iterable[Hashable]) -> Hashable | None:
    if kind == "completions":
        return "alias"
    return next(iter(columns), None)  # persona's table first column
