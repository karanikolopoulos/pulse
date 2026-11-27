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
