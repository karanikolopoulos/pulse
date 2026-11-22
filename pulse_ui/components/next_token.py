"""Next-token explorer: the model's likeliest next tokens after the poll's prompt and a prefix."""

import streamlit as st

from pulse_ui.session import app, explorer
from pulse_ui.components.persona import inspected_poll

ROWS = 17  # as many as fit under the form in the inspector panel; more tokens scroll inside the table
ROW_HEIGHT = 33  # Streamlit's 35px row at the default 16px font, scaled to theme.baseFontSize 15


def show() -> None:
    """Samples on submit with the prompt from the form and the chosen persona."""
    if clause := app().connection.check():
        st.info(clause.msg)
        return

    max_logprobs = app().connection.model.max_logprobs
    with st.form("next_token_form", border=False), st.container(horizontal=True, vertical_alignment="bottom"):
        st.text_input(label="Completion prefix", help="Mind the leading whitespace!", key=explorer.key("completion"))
        st.number_input(
            label=f"Tokens (max {max_logprobs})",
            min_value=5,
            max_value=max_logprobs,
            value=min(128, max_logprobs),
            key=explorer.key("k"),
            width=160,
        )
        st.form_submit_button("Sample", icon=":material/play_arrow:", on_click=_sample)

    if explorer.sample_df is not None:
        st.dataframe(explorer.sample_df, height=(ROWS + 1) * ROW_HEIGHT + 3)  # header + ROWS rows, + borders


def _sample() -> None:
    poll = inspected_poll()
    if clause := app().inspection.check_explore(poll):
        st.toast(clause.msg)
        explorer.sample_df = None
        return

    explorer.sample_df = app().inspection.next_tokens(poll, prefix=explorer.completion or "", k=explorer.k)
