"""Which persona the inspectors send: none (the baseline), or the form's persona with its template rendered."""

import streamlit as st

from pulse_ui.session import analysis
from pulse.domain.poll import PulseConfig, with_persona
from pulse_ui.components.poll_form import draft_poll


@st.fragment
def controls() -> None:
    """The "Render persona" toggle and the value that fills the template; toggling reruns only these two."""
    with st.container(horizontal=True, vertical_alignment="center"):
        st.toggle("Render persona", **analysis.bind("render_persona"))
        st.text_input(
            "Persona value",
            placeholder="Fills {{ persona }}, e.g. a farmer",
            disabled=not analysis.render_persona,
            label_visibility="collapsed",
            on_change="ignore",  # read when ranking or sampling
            **analysis.bind("persona_value"),
        )


def inspected_poll() -> PulseConfig:
    """The form's poll with the persona the controls choose."""
    return with_persona(draft_poll(), render=analysis.render_persona, value=analysis.persona_value)
