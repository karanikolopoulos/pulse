"""The right panel: rank the poll's completions or sample next tokens, as the view switch says."""

import streamlit as st

from pulse_ui.session import analysis
from pulse_ui.components import ranking, next_token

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
    """Ranking, sampling and switching rerun only this panel."""
    # the fixed height lives inside the fragment, so it's the direct parent a stretch table fills
    with st.container(border=True, height=height, gap="xsmall"):
        if analysis.view == "Rank":
            ranking.show()
        else:
            next_token.show()
