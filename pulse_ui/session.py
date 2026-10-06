"""What the UI keeps between Streamlit reruns: this session's `Pulse`, and screen state grouped by concern.

    form.persona = "You are a voter."          # st.session_state["PollForm.persona"]
    st.text_input("Persona", **form.bind("persona"))
    pulse().check_run(form.selected_task)

State only: pages decide what to do with it, the facade does it.
"""

import inspect

from typing import Any, ClassVar

import pandas as pd
import streamlit as st

from pulse.bootstrap import bootstrap
from pulse_ui.storage import shared_storage
from pulse.application import Pulse, Ranker

_PULSE = "pulse"


def pulse() -> Pulse:
    """This browser session's `Pulse`, built by `bootstrap()` on first use over the server's shared storage."""
    if _PULSE not in st.session_state:
        st.session_state[_PULSE] = bootstrap(storage=shared_storage())
    return st.session_state[_PULSE]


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

    def bind(self, field: str) -> dict[str, str]:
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


class PollForm(SessionGroup):
    """The poll being edited; its fields are widgets shared by the polling and explorer pages."""

    selected_task: str | None = None  # polls selectbox
    poll_name: str | None = None  # saved poll the form edits
    new_poll_name: str | None = None  # save dialog input
    save_error: str | None = None  # why the save dialog's last attempt failed
    persona: str | None = None
    question: str | None = None
    answer: str | None = None
    selected_persona: str | None = None
    selected_completions: str | None = None


class Analysis(SessionGroup):
    view: str = "Rank"  # inspector: "Rank" or "Next token"
    render_persona: bool = False  # off: the inspectors send no persona (the baseline)
    persona_value: str | None = None  # fills the persona template's placeholders
    rank_requested: bool = False  # Ctrl+R, consumed by the inspector in the same run
    ranker: Ranker | None = None  # kept so ranking the same poll again is instant
    rankings: tuple[pd.DataFrame, pd.DataFrame] | None = None


class Explorer(SessionGroup):
    completion: str | None = None  # prefix the next token follows
    k: int | None = None  # number of next tokens
    sample_df: pd.DataFrame | None = None


class Notices(SessionGroup):
    pending: list[str] | None = None  # toasts to show after the next rerun


class ResultsView(SessionGroup):
    task: str | None = None
    columns: list[str] | None = None  # completions multiselect


connection = ConnectionForm()
form = PollForm()
analysis = Analysis()
explorer = Explorer()
results_view = ResultsView()
notices = Notices()
