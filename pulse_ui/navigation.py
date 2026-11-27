import streamlit as st

from pulse_ui.utils.tools import Icon

PAGES = [
    st.Page("app_pages/referendum.py", title="Polling", icon=Icon.polling),
    st.Page("app_pages/results.py", title="Results", icon=Icon.results),
]


def init_pages() -> st.Page:
    return st.navigation(PAGES, position="hidden")
