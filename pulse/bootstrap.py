"""Composition root: the one place that decides which adapters PULSE runs on.

Streamlit opens the shared storage once per server, one storage per signed-in user, a guest storage per guest
session, and calls `bootstrap()` once per browser session;
tests call it with fakes in place of the defaults.
"""

import re
import uuid
import logging
import weakref
import posixpath

from collections.abc import Callable

from pulse.ports import Storage, ModelServer
from pulse.application import Pulse
from pulse.utils.paths import DATA, USERS
from pulse.adapters.storage import FileStorage
from pulse.adapters.vllm.client import VLLMConnection
from pulse.adapters.storage.files import exists, copy_tree, remove_tree

_LOGGER = logging.getLogger(__name__)

_USERNAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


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


def open_user_storage(username: str, root: str | None = None) -> Storage:
    """`username`'s own folder under `root` (by default the users folder), filled with the examples on first use."""
    if not _USERNAME.fullmatch(username):
        raise ValueError(f"{username!r} can't name a folder")
    folder = posixpath.join(str(root or USERS), username)
    if not exists(folder):
        copy_tree(DATA, folder)
        _LOGGER.info("Created user storage for %s from the examples", username)
    _LOGGER.info("User storage under %s", folder)
    return FileStorage(root=folder)


def _remove_guest(root: str) -> None:
    remove_tree(root)
    _LOGGER.info("Removed guest storage under %s", root)


def bootstrap(
    storage: Storage | None = None,
    connect: Callable[[str, str | None], ModelServer] = VLLMConnection.connect,
) -> Pulse:
    return Pulse(storage=storage or open_storage(), connect=connect)
