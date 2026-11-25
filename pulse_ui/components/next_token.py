"""Next-token explorer: the model's likeliest next tokens after the poll's prompt and a prefix."""

import streamlit as st

from pulse_ui.session import app, explorer
from pulse_ui.components.persona import inspected_poll

ROW_HEIGHT = 33  # px per dataframe row, the header included
OVERHEAD = 160  # px of the panel taken by the Inspect row, the prefix and token inputs and spacing, measured


def show(inspect: bool, height: int) -> None:
    """The prefix and how many tokens; samples when inspected, then shows the latest sample in whole rows that fill the
    panel's `height`."""
    model = app().connection.model
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.text_input(label="Completion prefix", help="Mind the leading whitespace!", key=explorer.key("completion"))
        st.number_input(
            label=f"Tokens (max {model.max_logprobs})" if model else "Tokens",
            min_value=5,
            max_value=model.max_logprobs if model else None,
            value=min(128, model.max_logprobs) if model else 128,
            key=explorer.key("k"),
            width=160,
        )

    if inspect:
        _sample()

    if explorer.sample_df is not None:
        rows = (height - OVERHEAD) // ROW_HEIGHT
        st.dataframe(explorer.sample_df, height=rows * ROW_HEIGHT + 3)


def _sample() -> None:
    poll = inspected_poll()
    if clause := app().inspection.check_explore(poll):
        st.error(clause.msg)
        explorer.sample_df = None
        return

    explorer.sample_df = app().inspection.next_tokens(poll, prefix=explorer.completion or "", k=explorer.k)
