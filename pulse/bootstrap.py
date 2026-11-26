"""Composition root: the one place that decides which adapters PULSE runs on.

Streamlit opens the shared storage once per server, a guest storage per guest session, and calls `bootstrap()`
once per browser session;
tests call it with fakes in place of the defaults.
"""

import uuid
import logging
import weakref

from collections.abc import Callable

from pulse.ports import Storage, ModelServer
from pulse.application import Pulse
from pulse.utils.paths import DATA
from pulse.adapters.storage import FileStorage
from pulse.adapters.vllm.client import VLLMConnection
from pulse.adapters.storage.files import copy_tree, remove_tree

_LOGGER = logging.getLogger(__name__)


def open_storage(root: str | None = None) -> Storage:
    """The poll library under `root`: a folder or any fsspec URL, by default the data folder."""
    root = root or DATA
    _LOGGER.info("Polls, tables and results under %s", root)
    return FileStorage(root=root)


def open_guest_storage() -> Storage:
    """A private copy of the data folder in memory, removed when the returned storage is garbage-collected."""
    root = f"memory://guests/{uuid.uuid4().hex}"
    copy_tree(DATA, root)
    storage = FileStorage(root=root)
    weakref.finalize(storage, _remove_guest, root)
    _LOGGER.info("Guest storage under %s", root)
    return storage


def _remove_guest(root: str) -> None:
    remove_tree(root)
    _LOGGER.info("Removed guest storage under %s", root)


def bootstrap(
    storage: Storage | None = None,
    connect: Callable[[str, str | None], ModelServer] = VLLMConnection.connect,
) -> Pulse:
    return Pulse(storage=storage or open_storage(), connect=connect)
