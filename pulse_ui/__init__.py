"""PULSE's Streamlit front end. `app` is the current session's Pulse: import it, call its use cases."""

from typing import Any, cast

import streamlit as st

from pulse.application import Pulse

_PULSE = "pulse"


def _current() -> Pulse:
    """This browser session's `Pulse`, built by `bootstrap()` on first use over the server's shared storage."""
    # imported on first use: the `pulse` launcher imports this package too and should start fast
    from pulse.bootstrap import bootstrap  # noqa: PLC0415
    from pulse_ui.storage import shared_storage  # noqa: PLC0415

    if not st.runtime.exists():
        raise RuntimeError("`app` is only available while a Streamlit app is running.")
    if _PULSE not in st.session_state:
        st.session_state[_PULSE] = bootstrap(storage=shared_storage())
    return st.session_state[_PULSE]


class _SessionPulse:
    # One importable object that resolves to the current session's Pulse on every access
    def __getattr__(self, name: str) -> Any:
        return getattr(_current(), name)


app = cast(Pulse, _SessionPulse())  # access to methods

__all__ = ["app"]
