import re

from pathlib import Path

import streamlit as st

from pulse.domain.poll import PulseConfig

_STYLE = Path(__file__).parent / "style.css"
_TEMPLATE_FIELD = re.compile(r"\{\{.*?\}\}")  # e.g. {{ state }} in a persona template


def poll_preview(poll: PulseConfig, *, rows: int, pairs: int, model: str | None) -> None:
    """The chat a poll asks, its template fields marked and its answer left open, and what a run of it sends:
    `rows` personas (1 without a personas table) by `pairs` completion pairs, to `model`."""
    st.html(_STYLE)
    with st.container(key="poll_preview", gap="xsmall"):
        if poll.persona:
            with st.chat_message("system", avatar=":material/badge:"):
                st.markdown(_TEMPLATE_FIELD.sub(r"`\g<0>`", poll.persona))
        with st.chat_message("user"):
            st.markdown(poll.question)
        with st.chat_message("assistant"):
            st.markdown(f"{poll.answer} …")

    personas, completions = poll.tables.personas, poll.tables.completions
    source = f"{rows} personas from `{personas}` × " if personas else ""
    st.markdown(f"{source}{pairs} completion pairs from `{completions}` · {rows * pairs * 2:,} requests to `{model}`")
