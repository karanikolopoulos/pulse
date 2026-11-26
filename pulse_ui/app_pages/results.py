import streamlit as st

from pulse_ui.session import app
from pulse_ui.components import runs, summary

saved = app().results.saved()  # read once per rerun

with st.sidebar:
    st.markdown("**Results**")
    result = runs.picker(saved)
    if result is not None:
        runs.delete_button(result)

if result is None:
    st.warning("No experiments found.")
    st.stop()

summary.show(result)
st.space("large")  # bottom padding
