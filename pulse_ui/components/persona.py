"""Which persona the inspectors send: none (the baseline), or the form's persona with its template rendered."""

import streamlit as st

from pulse_ui.session import analysis
from pulse.domain.poll import PulseConfig
from pulse_ui.components.poll_form import draft_poll


def controls() -> None:
    """The "Render persona" toggle and the value that fills the template, both read when inspecting."""
    st.toggle("Render persona", **analysis.bind("render_persona"))
    st.text_input(
        "Persona value",
        placeholder="Fills the persona template",
        label_visibility="collapsed",
        **analysis.bind("persona_value"),
    )


def inspected_poll() -> PulseConfig:
    """The form's poll with the persona the controls choose."""
    return draft_poll().with_persona(render=analysis.render_persona, value=analysis.persona_value)
