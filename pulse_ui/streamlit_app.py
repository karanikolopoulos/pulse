from pathlib import Path

import streamlit as st

from pulse_ui.navigation import init_pages
from pulse_ui.utils.logs import setup_logging
from pulse_ui.utils.notify import show_pending
from pulse_ui.components.sidebar import init_sidebar

setup_logging()

st.set_page_config(layout="wide")
st.html(Path(__file__).parent / ".streamlit" / "styles.css")  # read on every run, so edits show up on reload

show_pending()
page = init_pages()
st.header("PULSE - Polling Using LLM-based Sentiment Extraction")
init_sidebar()

page.run()
