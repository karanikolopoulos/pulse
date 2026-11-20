"""Connection form: connect to a model server and choose a model."""

import streamlit as st

from pulse_ui import app
from pulse_ui.session import connection


def show() -> None:
    with st.form("connection_form"):
        url = st.text_input(label="URL", placeholder="http://localhost:8000", **connection.bind("url"))
        api_key = st.text_input(label="API key", placeholder="EMPTY", type="password", **connection.bind("api_key"))

        if st.form_submit_button("Connect") and url:
            _connect(url=url, api_key=api_key)

    if app.connection.is_connected:
        if connection.credentials:
            st.caption(f"Connected to {connection.credentials['base_url']}")
        models = app.connection.models
        st.selectbox(
            label="Select a model",
            options=models,
            index=models.index(app.connection.model.model) if app.connection.model else None,
            on_change=_use_model,
            key=connection.key("model_choice"),
        )


def _connect(url: str, api_key: str) -> None:
    try:
        app.connection.connect(url, api_key or None)
    except ConnectionError as error:
        still = f" Still connected to {connection.credentials['base_url']}." if connection.credentials else ""
        st.toast(f"{error}{still}")
        return

    connection.credentials = {"base_url": url, "token": api_key}
    connection.model_choice = None  # the new connection has no model selected yet
    st.toast(f"Connected to {url}")


def _use_model() -> None:
    model = app.connection.use_model(connection.model_choice)
    if not model.max_logprobs_known:
        st.toast(f"Could not read max_logprobs for '{model.model}', using {model.max_logprobs}.")

    st.toast(f"Assigned model: {model.model}")
