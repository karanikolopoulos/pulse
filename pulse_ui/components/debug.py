from dataclasses import asdict

import streamlit as st

from pulse_ui.session import app, connection
from pulse_ui.utils.tools import Icon
from pulse_ui.components.persona import inspected_poll
from pulse_ui.components.poll_form import draft_poll

ON = {"", "true", "1", "yes"}


def enabled() -> bool:
    """Whether the URL asks for debugging: `?debug` alone, or set to true, 1 or yes in any case."""
    value = st.query_params.get("debug")
    return value is not None and value.lower() in ON


def panel() -> None:
    """The draft poll, the chat Inspect would send, and the connection, in a sidebar expander."""
    model = app().connection.model
    with st.sidebar.expander("Debug", icon=Icon.debug):
        st.caption("Draft poll")
        st.json(asdict(draft_poll()), expanded=False)
        st.caption("Inspected chat")
        st.json(inspected_poll().chat, expanded=False)
        st.caption("Connection")
        st.json(
            {
                "server": (connection.credentials or {}).get("base_url"),
                "connected": app().connection.is_connected,
                "model": model.model if model else None,
                "max_logprobs": model.max_logprobs if model else None,
                "max_logprobs_known": model.max_logprobs_known if model else None,
                "chat_template": model.has_chat_template if model else None,
                "batch_size": connection.batch_size,
            },
            expanded=False,
        )
