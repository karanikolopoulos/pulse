"""Connection form: connect to a model server and choose a model."""

import streamlit as st

from pulse_ui.session import app, connection
from pulse_ui.utils.notify import notify


@st.fragment(run_every="10s")
def show() -> None:
    state = "connected" if app().connection.alive() else "disconnected"
    with st.container(border=True, key=f"connection_{state}"), st.form("connection_form", border=False):
        url = st.text_input(label="URL", placeholder="http://localhost:8000", **connection.bind("url"))
        api_key = st.text_input(label="API key", placeholder="EMPTY", type="password", **connection.bind("api_key"))

        if st.form_submit_button("Connect") and url:
            _connect(url=url, api_key=api_key)

    if not app().connection.is_connected:
        return

    choice = st.selectbox(
        label="Select a model",
        options=app().connection.models,
        index=None,
        **connection.bind("model_choice"),
    )
    current = app().connection.model
    if choice and (current is None or current.model != choice):
        _use_model(choice)


def _connect(url: str, api_key: str) -> None:
    try:
        app().connection.connect(url, api_key or None)
    except ConnectionError as error:
        still = f" Still connected to {connection.credentials['base_url']}." if connection.credentials else ""
        st.toast(f"{error}{still}")
        return

    connection.credentials = {"base_url": url, "token": api_key}
    connection.model_choice = None  # the new connection has no model selected yet
    notify(f"Connected to `{url}`")
    st.rerun()


def _use_model(choice: str) -> None:
    model = app().connection.use_model(choice)
    if not model.max_logprobs_known:
        st.toast(f"Could not read max_logprobs for '{model.model}', using {model.max_logprobs}.")

    st.toast(f"Assigned model: {model.model}")
