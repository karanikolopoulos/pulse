"""Files under one root, on any fsspec filesystem: a local folder, a mounted bucket, or hf://buckets/<user>/<bucket>."""

import posixpath
import threading

from pathlib import Path

import pandas as pd

from fsspec.core import url_to_fs

from pulse.domain.tables import read_table


class Files:
    """Text and tables under `root`. Writes and removals hold a lock: one instance serves every session."""

    def __init__(self, root: str | Path):
        self.fs, self.root = url_to_fs(str(root))
        self._lock = threading.Lock()

    def path(self, folder: str, filename: str) -> str:
        return posixpath.join(self.root, folder, filename)

    def glob(self, folder: str, *patterns: str) -> list[str]:
        return sorted(path for pattern in patterns for path in self.fs.glob(self.path(folder, pattern)))

    def read(self, path: str) -> str:
        with self.fs.open(path, "r", encoding="utf-8") as f:
            return f.read()

    def write(self, path: str, text: str) -> None:
        with self._lock:
            self.fs.makedirs(posixpath.dirname(path), exist_ok=True)
            with self.fs.open(path, "w", encoding="utf-8") as f:
                f.write(text)

    def remove(self, path: str) -> None:
        with self._lock:
            self.fs.rm(path)

    def read_table(self, path: str) -> pd.DataFrame:
        with self.fs.open(path, "r", encoding="utf-8") as f:
            return read_table(path, f)

    def write_table(self, path: str, df: pd.DataFrame) -> None:
        self.write(path, df.to_csv(index=False) if path.endswith(".csv") else df.to_json(orient="records", indent=4))


def copy_tree(source: str | Path, target: str) -> None:
    """Copies the local folder `source` into `target`, a folder or any fsspec URL."""
    fs, root = url_to_fs(target)
    fs.put(f"{source}/", root, recursive=True)


def exists(root: str) -> bool:
    """Whether anything is stored under `root`, a folder or any fsspec URL."""
    fs, path = url_to_fs(root)
    return fs.exists(path)


def remove_tree(root: str) -> None:
    """Removes `root` and everything under it, if it exists."""
    fs, path = url_to_fs(root)
    if fs.exists(path):
        fs.rm(path, recursive=True)


def stem(path: str) -> str:
    """The file name without folder or extension: the poll, table or result name."""
    return posixpath.splitext(posixpath.basename(path))[0]
