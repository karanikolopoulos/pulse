"""What the UI keeps between Streamlit reruns: screen state grouped by concern.

    form.persona = "You are a voter."          # st.session_state["PollForm.persona"]
    st.text_input("Persona", **form.bind("persona"))

Pages decide what to do with it, and `app()`, the session's Pulse, does it.
"""

import os
import inspect

from typing import Any, Literal, ClassVar, TypedDict

import pandas as pd
import streamlit as st

from pulse.bootstrap import bootstrap, open_guest_storage
from pulse_ui.storage import user_storage, shared_storage
from pulse.application import Pulse

LOCAL = os.environ.get("PULSE_LOCAL") == "1"  # set by `pulse --local`


class Binding(TypedDict):
    """The widget kwargs `SessionGroup.bind` returns, typed so a widget's overloads can match them."""

    key: str
    persist_state: Literal["session"]


class SessionGroup:
    """Fields declared like a dataclass; each lives in `st.session_state` under "<Group>.<field>".

    Reading a field that was never set returns its declared default. A widget's field can only be
    set before the widget renders in the current run, e.g. in a callback.
    """

    _defaults: ClassVar[dict[str, Any]]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls._defaults = {}
        for name in inspect.get_annotations(cls):
            cls._defaults[name] = cls.__dict__.get(name)
            if name in cls.__dict__:
                delattr(cls, name)  # reads fall through to __getattr__

    def key(self, field: str) -> str:
        if field not in self._defaults:
            raise AttributeError(f"{type(self).__name__} has no field {field!r}")
        return f"{type(self).__name__}.{field}"

    def bind(self, field: str) -> Binding:
        """Widget kwargs: the widget edits this field and keeps its value when switching pages."""
        return {"key": self.key(field), "persist_state": "session"}

    def __getattr__(self, field: str) -> Any:
        return st.session_state.get(self.key(field), self._defaults[field])

    def __setattr__(self, field: str, value: Any) -> None:
        st.session_state[self.key(field)] = value

    def __delattr__(self, field: str) -> None:
        st.session_state.pop(self.key(field), None)


class ConnectionForm(SessionGroup):
    url: str | None = None  # connection form inputs: keyed, so a changed default never replaces the widget
    api_key: str | None = None
    credentials: dict[str, str] | None = None  # the last successful connection
    model_choice: str | None = None  # model selectbox
    batch_size: int = 1  # prompts per request when running a poll


class PollForm(SessionGroup):
    """The poll being edited; its fields are widgets shared by the polling and explorer pages.

    The draft poll's fields map to a `PulseConfig` in `poll_form.draft_poll` and back in `poll_form.fill`.
    """

    selected_task: str | None = None  # polls selectbox
    new_poll_name: str | None = None  # save dialog input
    save_error: str | None = None  # why the save dialog's last attempt failed
    # the draft poll
    name: str | None = None  # saved poll the form edits
    persona: str | None = None
    question: str | None = None
    answer: str | None = None
    personas_table: str | None = None  # table pickers bind "<kind>_table"
    completions_table: str | None = None


class Analysis(SessionGroup):
    view: str = "Rank"  # inspector: "Rank" or "Next token"
    render_persona: bool = False  # off: the inspectors send no persona (the baseline)
    persona_value: str | None = None  # fills the persona template's placeholders
    rankings: tuple[pd.DataFrame, pd.DataFrame] | None = None


class Explorer(SessionGroup):
    completion: str | None = None  # prefix the next token follows
    k: int = 128  # number of next tokens
    sample_df: pd.DataFrame | None = None


class Notices(SessionGroup):
    pending: list[str] | None = None  # toasts to show after the next rerun


class Account(SessionGroup):
    mode: Literal["guest", "local"] | None = "local" if LOCAL else None  # None until the storage dialog is answered


class ResultsView(SessionGroup):
    task: str | None = None
    columns: list[str] | None = None  # completions multiselect


connection = ConnectionForm()
form = PollForm()
analysis = Analysis()
explorer = Explorer()
results_view = ResultsView()
notices = Notices()
account = Account()


def signed_in() -> bool:
    """Signed in with Hugging Face; False also on servers without [auth], where st.user has no login state."""
    return bool(st.user.get("is_logged_in", False))


def app() -> Pulse:
    """This session's Pulse, built on first use: over the data folder, the user's own folder, or a guest copy."""
    if "pulse" not in st.session_state:
        if account.mode == "local":
            storage = shared_storage()
        elif signed_in():
            storage = user_storage(str(st.user.get("preferred_username")))
        else:
            storage = open_guest_storage()
        st.session_state["pulse"] = bootstrap(storage=storage)
    return st.session_state["pulse"]
