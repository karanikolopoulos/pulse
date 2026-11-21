from enum import StrEnum
from pathlib import Path

import streamlit as st


def load_css(file_path: Path) -> None:
    """Inject a stylesheet; st.html reads the file on every run, so edits show up on reload."""
    st.html(file_path)


class Placeholder(StrEnum):
    persona = "You are a citizen of the U.S."
    question = "Who will you vote for in the 2024 U.S. presidential election?"
    answer = "I will vote for"
