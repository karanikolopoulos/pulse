import streamlit as st

from pulse.bootstrap import open_storage, open_user_storage
from pulse.application import Storage


@st.cache_resource(show_spinner=False)
def shared_storage() -> Storage:
    """The examples folder, shared by every session of `pulse --local`."""
    return open_storage()


@st.cache_resource(show_spinner="Opening your storage…")
def user_storage(username: str) -> Storage:
    """One per signed-in user, shared by all of their sessions."""
    return open_user_storage(username)
