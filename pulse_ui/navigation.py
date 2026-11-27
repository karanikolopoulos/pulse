import streamlit as st

from pulse_ui.utils.tools import Icon

PAGES = [
    st.Page("app_pages/referendum.py", title="Polling", icon=Icon.polling),
    st.Page("app_pages/results.py", title="Results", icon=Icon.results),
]


def init_pages() -> st.Page:
    """Register the pages and return the one to run."""
    return st.navigation(PAGES, position="hidden")
