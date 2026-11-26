"""The right panel: rank the poll's completions or sample next tokens, as the view switch says."""

import streamlit as st

from pulse_ui.session import analysis
from pulse_ui.components import persona, ranking, next_token
from pulse_ui.utils.tools import Icon

VIEWS = ("Rank", "Next token")


def switch() -> None:
    """Lives outside the panel's fragment; switching reruns only the panel."""
    analysis.view = analysis.view  # store the declared default before the widget first reads its key
    st.segmented_control(
        "Inspector",
        VIEWS,
        required=True,
        label_visibility="collapsed",
        on_change=lambda: st.rerun("inspector"),
        **analysis.bind("view"),
    )


@st.fragment(key="inspector")
def panel(height: int) -> None:
    """One form holds the persona, the view's inputs and Inspect, so Enter inspects too; Inspect ranks or samples as
    the view switch says, and reruns only this panel."""
    with st.container(border=True, height=height, gap="xsmall"), st.form("inspector_form", border=False):
        with st.container(horizontal=True, vertical_alignment="center"):
            persona.controls()
            inspect = st.form_submit_button("Inspect", icon=Icon.run, type="primary")

        if analysis.view == "Rank":
            ranking.show(inspect=inspect, height=height)
        else:
            next_token.show(inspect=inspect, height=height)
