"""Composition root: the one place that decides which adapters PULSE runs on.

Streamlit opens the storage once per server and calls `bootstrap()` once per browser session;
tests call it with fakes in place of the defaults.
"""

import logging

from collections.abc import Callable

from pulse.ports import Storage, ModelServer
from pulse.application import Pulse
from pulse.utils.paths import DATA
from pulse.adapters.storage import FileStorage
from pulse.adapters.vllm.client import VLLMConnection

_LOGGER = logging.getLogger(__name__)


def open_storage(root: str | None = None) -> Storage:
    """The poll library under `root`: a folder or any fsspec URL, by default the data folder."""
    root = root or DATA
    _LOGGER.info("Polls, tables and results under %s", root)
    return FileStorage(root=root)


def bootstrap(
    storage: Storage | None = None,
    connect: Callable[[str, str | None], ModelServer] = VLLMConnection.connect,
) -> Pulse:
    return Pulse(storage=storage or open_storage(), connect=connect)
