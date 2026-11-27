"""The poll library as a Streamlit connection: one storage per server, shared by every browser session.

The root comes from `root` in `[connections.pulse_storage]` of secrets.toml (e.g. an hf://buckets/... URL),
else the data folder.
"""

import streamlit as st

from streamlit.connections import BaseConnection

from pulse.bootstrap import open_storage, open_user_storage
from pulse.application import Storage


class StorageConnection(BaseConnection[Storage]):
    def _connect(self, **kwargs) -> Storage:
        return open_storage(kwargs.get("root") or self._secrets.get("root"))

    @property
    def storage(self) -> Storage:
        return self._instance


def shared_storage() -> Storage:
    """Cached by `st.connection` (st.cache_resource underneath): every session gets the same instance."""
    return st.connection("pulse_storage", type=StorageConnection).storage


@st.cache_resource(show_spinner="Opening your storage…")
def user_storage(username: str) -> Storage:
    """One per signed-in user, shared by all of their sessions."""
    return open_user_storage(username)
