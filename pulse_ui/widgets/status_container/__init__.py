from pathlib import Path

import streamlit as st

from streamlit.delta_generator import DeltaGenerator

_STYLE = Path(__file__).parent / "style.css"


def status_container(alive: bool) -> DeltaGenerator:
    """A bordered container that breathes green while `alive` and turns red when not."""
    st.html(_STYLE)
    return st.container(border=True, key=f"status_container_{'alive' if alive else 'down'}")
