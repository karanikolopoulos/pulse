"""Sidebar: conference logo, page links and the connection form."""

import streamlit as st

from pulse_ui.components import connection
from pulse_ui.navigation import PAGES
from pulse_ui.widgets.sidebar_nav import sidebar_nav


def init_sidebar() -> None:
    with st.sidebar:
        sidebar_nav(PAGES)
        connection.show()
