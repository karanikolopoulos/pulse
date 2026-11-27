"""Sidebar: conference logo, page links and the session's mode on every page; each page adds its own controls below."""

import streamlit as st

from pulse_ui.components import welcome
from pulse_ui.navigation import PAGES
from pulse_ui.widgets.sidebar_nav import sidebar_nav


def init_sidebar() -> None:
    with st.sidebar:
        sidebar_nav(PAGES)
        welcome.status()
