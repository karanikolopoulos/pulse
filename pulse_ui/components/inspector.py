import streamlit as st

from pulse_ui.session import analysis
from pulse_ui.components import persona, ranking, next_token
from pulse_ui.utils.tools import Icon

VIEWS = ("Rank", "Next token")


def switch() -> None:
    """The Rank / Next token view switch."""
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
    """The persona, the view's inputs and Inspect, in one form."""
    with st.container(border=True, height=height, gap="xsmall"), st.form("inspector_form", border=False):
        with st.container(horizontal=True, vertical_alignment="center"):
            persona.controls()
            inspect = st.form_submit_button("Inspect", icon=Icon.run, type="primary")

        if analysis.view == "Rank":
            ranking.show(inspect=inspect, height=height)
        else:
            next_token.show(inspect=inspect, height=height)
