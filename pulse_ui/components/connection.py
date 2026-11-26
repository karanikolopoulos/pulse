"""Connection form: connect to a model server and choose a model."""

import streamlit as st

from pulse_ui.session import app, connection
from pulse_ui.utils.tools import Icon
from pulse_ui.utils.notify import notify
from pulse_ui.widgets.status_container import status_container

BATCH_SIZES = (1, 8, 16, 32, 64, 128, 256)
BATCH_HELP = (
    "- **1**: deterministic\n"
    "- **Higher**: faster, but scores may shift by up to ±0.2\n\n"
    "Serve with `VLLM_BATCH_INVARIANT=1` for both."
)


@st.fragment(run_every="10s")
def show() -> None:
    with status_container(alive=app().connection.alive()):
        with st.form("connection_form", border=False):
            url = st.text_input(label="URL", placeholder="http://localhost:8000", **connection.bind("url"))
            api_key = st.text_input(label="API key", placeholder="EMPTY", type="password", **connection.bind("api_key"))
            with st.container(horizontal=True):
                connect = st.form_submit_button("Connect", type="primary", icon=Icon.connect, width="stretch")
                ping = st.form_submit_button(
                    "Ping",
                    icon=Icon.ping,
                    width="stretch",
                    help="Checks that a server answers at this URL, without connecting",
                )

        if connect and url:
            _connect(url=url, api_key=api_key)
        if ping and url:
            _ping(url=url, api_key=api_key)

        if not app().connection.is_connected:
            return

        choice = st.selectbox(
            label="Select a model",
            options=app().connection.models,
            index=None,
            **connection.bind("model_choice"),
        )
        current = app().connection.model
        if choice is None and current is not None:
            _drop_model()
        elif choice and (current is None or current.model != choice):
            _use_model(choice)

        st.select_slider("Batch size", options=BATCH_SIZES, help=BATCH_HELP, **connection.bind("batch_size"))


def _connect(url: str, api_key: str) -> None:
    try:
        app().connection.connect(url, api_key or None)
    except ConnectionError as error:
        still = f" Still connected to {connection.credentials['base_url']}." if connection.credentials else ""
        st.toast(_plain(f"{error}{still}"))
        return

    connection.credentials = {"base_url": url, "token": api_key}
    connection.model_choice = None  # the new connection has no model selected yet
    notify(f"Connected to `{url}`")
    st.rerun()


def _ping(url: str, api_key: str) -> None:
    try:
        took = app().connection.ping(url, api_key or None)
    except ConnectionError as error:
        st.toast(_plain(str(error)))
        return
    st.toast(f"`{url}`  \nPong {Icon.pong} {took * 1000:.0f} ms")


def _use_model(choice: str) -> None:
    try:
        model = app().connection.use_model(choice)
    except ConnectionError as error:
        notify(_plain(str(error)))
        del connection.model_choice
        st.rerun()
    if not model.max_logprobs_known:
        notify(f"Could not read max_logprobs for '{model.model}', using {model.max_logprobs}.")
    notify(f"Assigned model: {model.model}")
    st.rerun()


def _drop_model() -> None:
    app().connection.drop_model()
    notify("No model assigned")
    st.rerun()


def _plain(text: str) -> str:
    """`text` with its URLs shown as text, not turned into links by Markdown."""
    return text.replace("://", "\\://")
