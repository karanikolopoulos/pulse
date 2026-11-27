"""Storages shared across browser sessions: the data folder for `pulse --local`, and one per signed-in user.

Both are cached with st.cache_resource, so every session that asks for the same one gets the same instance, and
with it the same write lock. The data folder is PULSE_DATA_DIR, the users' folders are under PULSE_USERS_DIR.
"""

import streamlit as st

from pulse.bootstrap import open_storage, open_user_storage
from pulse.application import Storage


@st.cache_resource(show_spinner=False)
def shared_storage() -> Storage:
    """The data folder, shared by every session of `pulse --local`."""
    return open_storage()


@st.cache_resource(show_spinner="Opening your storage…")
def user_storage(username: str) -> Storage:
    """One per signed-in user, shared by all of their sessions."""
    return open_user_storage(username)
