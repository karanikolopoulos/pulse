import re
import math

from pathlib import Path

import streamlit as st

from pulse.domain.poll import PulseConfig
from pulse_ui.utils.tools import Icon

_STYLE = Path(__file__).parent / "style.css"
_TEMPLATE_FIELD = re.compile(r"\{\{.*?\}\}")  # e.g. {{ state }} in a persona template


def poll_preview(poll: PulseConfig, *, rows: int, pairs: int, model: str | None, batch_size: int = 1) -> None:
    """The chat a poll asks, its template fields marked and its answer left open, and what a run of it sends:
    `rows` personas (1 without a personas table) by `pairs` completion pairs, to `model`, `batch_size` per request."""
    st.html(_STYLE)
    with st.container(key="poll_preview", gap="xsmall"):
        if poll.persona:
            with st.chat_message("system", avatar=Icon.persona):
                st.markdown(_TEMPLATE_FIELD.sub(r"`\g<0>`", poll.persona))
        with st.chat_message("user"):
            st.markdown(poll.question)
        with st.chat_message("assistant"):
            st.markdown(f"{poll.answer} …")

    personas, completions = poll.tables.personas, poll.tables.completions
    source = f"{rows} personas from `{personas}` × " if personas else ""
    prompts = rows * pairs * 2
    requests = math.ceil(prompts / batch_size)
    st.markdown(
        f"{source}{pairs} completion pairs from `{completions}` · "
        f"{prompts:,} prompts over {requests:,} requests to `{model}`"
    )
