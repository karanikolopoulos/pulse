"""Toasts that survive `st.rerun()`: queue them now, show them at the start of the next run.

A callback during a fragment rerun queues its toasts too, for the fragment to show when it reruns.

`attempt` runs a use case and shows why it was blocked, instead of raising.
"""

from collections.abc import Callable

import streamlit as st

from pulse_ui.session import notices
from pulse.application import Blocked


def notify(message: str) -> None:
    notices.pending = [*(notices.pending or []), message]


def show_pending() -> None:
    for message in notices.pending or []:
        st.toast(message)
    del notices.pending


def attempt(action: Callable[..., object], *args, show: Callable[[str], object] = st.toast, **kwargs) -> bool:
    """Run `action`; if a guard or storage blocks it, `show` the reason. True if it ran."""
    try:
        action(*args, **kwargs)
    except Blocked as blocked:
        show(blocked.clause.msg)
        return False
    return True
