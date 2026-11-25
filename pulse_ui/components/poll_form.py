"""The poll being edited: choose a saved poll, edit its prompts, save, run or delete it."""

import time
import logging

from dataclasses import replace

import streamlit as st

from pulse_ui.session import app, form
from pulse.application import Blocked
from pulse.domain.poll import TableKind, PollTables, PulseConfig
from pulse_ui.components import tables
from pulse_ui.utils.tools import Placeholder as ph
from pulse_ui.utils.notify import notify, attempt, show_pending
from pulse_ui.widgets.poll_preview import poll_preview
from pulse_ui.widgets.progress_bars import ProgressBars

_LOGGER = logging.getLogger(__name__)

CLOSE_AFTER = 5  # seconds the run dialog stays open after a successful run


def draft_poll() -> PulseConfig:
    """The poll as currently entered in the form."""
    return PulseConfig(
        name=form.name,
        persona=form.persona,
        question=form.question,
        answer=form.answer,
        tables=PollTables(personas=form.personas_table, completions=form.completions_table),
    )


def fill(poll: PulseConfig) -> None:
    """Show `poll` in the form, the inverse of `draft_poll`; only before its widgets render, e.g. in a callback."""
    form.name, form.persona, form.question, form.answer = poll.name, poll.persona, poll.question, poll.answer
    form.personas_table, form.completions_table = poll.tables.personas, poll.tables.completions


def is_update() -> bool:
    """The form edits the selected, saved poll rather than a new one."""
    return bool(form.selected_task) and form.name == form.selected_task


def selector() -> None:
    """Saved polls, and the save / run / delete buttons."""
    t_col, btn_col = st.columns((0.4, 0.6), vertical_alignment="bottom")
    t_col.selectbox(
        label="Polls",
        options=app().polls.names(),
        index=None,
        placeholder="Select a poll",
        **form.bind("selected_task"),
        on_change=_load,
    )

    disabled = not form.selected_task
    with btn_col.container(horizontal=True):
        if st.button("Save", icon=":material/save:", key="save_task", width="stretch"):
            save()
        if st.button("Run", icon=":material/play_arrow:", disabled=disabled, key="run_task", width="stretch"):
            run()
        delete = st.button("Delete", icon=":material/delete:", disabled=disabled, key="delete_task", width="stretch")
        if delete and attempt(app().polls.delete, form.selected_task):
            notify(f"Poll '{form.selected_task}' deleted.")
            st.rerun()


@st.fragment
def editor() -> None:
    """The whole poll form: choosing polls and tables reruns only this panel."""
    show_pending()
    selector()
    prompts()
    with st.container(border=True, gap=None):
        tables.picker("completions")


def prompts() -> None:
    """Persona (optionally a template filled from a personas table), question and answer."""
    st.markdown("**Prompts**")
    with st.container(border=True, gap=None):
        st.text_input(label="Persona", placeholder="You are {{ persona }}.", **form.bind("persona"))
        with st.expander("Batch personas"):
            tables.picker("personas")
        st.text_input(label="Question", placeholder=ph.question, **form.bind("question"))
        st.text_input(label="Answer", placeholder=ph.answer, **form.bind("answer"))


def save() -> None:
    """Update the selected poll, or open the dialog that saves the form as a new poll."""
    if is_update():
        _update(draft_poll())
    elif failure := app().polls.check_save(draft_poll()):
        st.toast(failure.msg)  # e.g. incomplete prompts: no point asking for a name
    else:
        form.new_poll_name, form.save_error = None, None  # a fresh dialog
        _save_as()


def run() -> None:
    """Run the selected saved poll with the chosen model."""
    if clause := app().polls.check_run(form.selected_task):
        st.toast(clause.msg)
        return

    _run(name=form.selected_task)


def _load() -> None:
    """Fill the form with the selected saved poll, or clear it."""
    poll, problems = app().polls.load(form.selected_task) if form.selected_task else (PulseConfig(), [])
    fill(poll)
    for clause in problems:
        notify(clause.msg)


def _update(poll: PulseConfig) -> None:
    if attempt(app().polls.save, poll):
        notify("Poll updated.")
        st.rerun()


@st.dialog("Save poll", width="small", on_dismiss=st.rerun)
def _save_as() -> None:
    st.text_input(label="Poll name", key=form.key("new_poll_name"))
    st.button("Save", on_click=_create)  # always enabled: the click itself carries the typed name

    if form.save_error:
        st.error(form.save_error)


def _create() -> None:
    """The dialog's on_click: reads the name typed at click time, and may set the polls selectbox's key."""
    poll = replace(draft_poll(), name=(form.new_poll_name or "").strip())
    try:
        app().polls.save(poll)
    except Blocked as blocked:
        form.save_error = blocked.clause.msg
        return

    form.name, form.selected_task = poll.name, poll.name
    notify("Poll saved.")
    st.rerun()  # close the dialog


@st.dialog("Run poll", width="large", dismissible=False)
def _run(name: str) -> None:
    saved, _ = app().polls.load(name)
    personas, completions = saved.tables.personas, saved.tables.completions
    poll_preview(
        saved,
        rows=_rows("personas", personas) or 1,
        pairs=_rows("completions", completions),
        model=app().connection.state.model,
    )
    st.divider()

    if warning := app().polls.unsaved_changes(name, draft_poll()):
        st.caption(warning.msg)

    try:
        with st.spinner(f"Running {name} poll"):
            results = app().polls.run(name, progress=ProgressBars(st.container()))
    except Exception as error:
        _LOGGER.exception("Run of poll %r failed", name)
        st.error(f"Run failed: {error}")
        st.button("Close", on_click=st.rerun)
        return

    message = f"Run completed for poll '{name}' with model '{results.model}'"
    st.success(message, icon=":material/check_circle:")
    countdown = st.empty()
    for seconds in range(CLOSE_AFTER, 0, -1):
        countdown.caption(f"Closing dialog in {seconds}...")
        time.sleep(1)

    notify(message)
    st.rerun()


def _rows(kind: TableKind, name: str | None) -> int:
    return len(app().tables.get(kind, name)) if name else 0
