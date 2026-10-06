"""The `Storage` port on files: polls, personas and completions tables, and results under one fsspec root."""

from pulse.adapters.storage.file_storage import FileStorage

__all__ = ["FileStorage"]
