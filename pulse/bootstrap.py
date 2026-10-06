"""Composition root: the one place that decides which adapters PULSE runs on.

Streamlit opens the storage once per server and calls `bootstrap()` once per browser session;
tests call it with fakes in place of the defaults.
"""

from collections.abc import Callable

from pulse.ports import Storage, ModelServer
from pulse.application import Pulse
from pulse.utils.paths import DATA
from pulse.adapters.storage import FileStorage
from pulse.adapters.vllm.client import VLLMConnection


def open_storage(root: str | None = None) -> Storage:
    """The poll library under `root`: a folder or any fsspec URL, by default the data folder."""
    return FileStorage(root=root or DATA)


def bootstrap(
    storage: Storage | None = None,
    connect: Callable[[str, str | None], ModelServer] = VLLMConnection.connect,
) -> Pulse:
    return Pulse(storage=storage or open_storage(), connect=connect)
