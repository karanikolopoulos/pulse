"""The run dialog: preview a saved poll, follow its run stage by stage, then confirm and close."""

import time
import logging

import streamlit as st

from pulse_ui.session import app, connection
from pulse.domain.poll import PulseConfig
from pulse.domain.tables import TableKind
from pulse_ui.utils.tools import Icon
from pulse_ui.utils.notify import notify
from pulse_ui.widgets.poll_preview import poll_preview
from pulse_ui.widgets.progress_bars import ProgressBars

_LOGGER = logging.getLogger(__name__)

CLOSE_AFTER = 5  # seconds the dialog stays open after a successful run


@st.dialog("Run poll", width="large", dismissible=False)
def show(name: str, draft: PulseConfig) -> None:
    """Runs the saved poll `name`, noting first if `draft`, the poll in the form, differs from it."""
    saved, _ = app().polls.load(name)
    personas, completions = saved.tables.personas, saved.tables.completions
    poll_preview(
        saved,
        rows=_rows("personas", personas) or 1,
        pairs=_rows("completions", completions),
        model=app().connection.state.model,
        batch_size=connection.batch_size,
    )
    st.divider()

    if warning := app().polls.unsaved_changes(name, draft):
        st.caption(warning.msg)

    try:
        with st.spinner(f"Running {name} poll"):
            results = app().polls.run(name, progress=ProgressBars(st.container()), batch_size=connection.batch_size)
    except Exception as error:
        _LOGGER.exception("Run of poll %r failed", name)
        st.error(f"Run failed: {error}")
        st.button("Close", on_click=st.rerun)
        return

    message = f"Run completed for poll '{name}' with model '{results.model}'"
    st.success(message, icon=Icon.success)
    countdown = st.empty()
    for seconds in range(CLOSE_AFTER, 0, -1):
        countdown.caption(f"Closing dialog in {seconds}...")
        time.sleep(1)

    notify(message)
    st.rerun()


def _rows(kind: TableKind, name: str | None) -> int:
    return len(app().tables.get(kind, name)) if name else 0
