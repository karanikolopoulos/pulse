"""The poll being edited: choose a saved poll, edit its prompts, save, run or delete it."""

from dataclasses import replace

import streamlit as st

from pulse_ui import app
from pulse_ui.session import form
from pulse.application import Blocked
from pulse.domain.poll import PulseConfig
from pulse_ui.components import tables
from pulse_ui.utils.tools import Placeholder as ph
from pulse_ui.utils.notify import notify, attempt


def draft_poll() -> PulseConfig:
    """The poll as currently entered in the form."""
    return PulseConfig(
        name=form.poll_name,
        persona=form.persona,
        docs=form.selected_persona,
        question=form.question,
        answer=form.answer,
        completions=form.selected_completions,
    )


def is_update() -> bool:
    """The form edits the selected, saved poll rather than a new one."""
    return bool(form.selected_task) and form.poll_name == form.selected_task


def selector() -> None:
    """Saved polls, and the save / run / delete buttons."""
    t_col, btn_col = st.columns((0.4, 0.6), vertical_alignment="bottom")
    t_col.selectbox(
        label="Polls",
        options=app.polls(),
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
        if delete and attempt(app.delete_poll, form.selected_task):
            notify(f"Poll '{form.selected_task}' deleted.")
            st.rerun()


@st.fragment
def editor() -> None:
    """The whole poll form: choosing polls and tables reruns only this panel."""
    selector()
    prompts()
    with st.container(border=True):
        tables.completions()


def prompts() -> None:
    """Persona (optionally a template filled from a personas table), question and answer."""
    st.markdown("**Prompts**")
    with st.container(border=True):
        st.text_input(label="Persona", placeholder="You are {{ persona }}.", **form.bind("persona"))
        with st.expander("Batch personas"):
            tables.picker("personas")
        st.text_input(label="Question", placeholder=ph.question, **form.bind("question"))
        st.text_input(label="Answer", placeholder=ph.answer, **form.bind("answer"))


def save() -> None:
    """Update the selected poll, or open the dialog that saves the form as a new poll."""
    if is_update():
        _update(draft_poll())
    elif failure := app.check_save(draft_poll()):
        st.toast(failure.msg)  # e.g. incomplete prompts: no point asking for a name
    else:
        form.new_poll_name, form.save_error, form.saved = None, None, False  # a fresh dialog
        _save_as()


def run() -> None:
    """Run the selected saved poll with the chosen model."""
    if clause := app.check_run(form.selected_task):
        st.toast(clause.msg)
        return

    _run(name=form.selected_task)


def _reset() -> None:
    for field in ("poll_name", "persona", "question", "answer", "selected_persona", "selected_completions"):
        setattr(form, field, None)


def _load() -> None:
    """Fill the form with the selected saved poll."""
    if not (task_name := form.selected_task):
        _reset()
        return

    poll, problems = app.load_poll(task_name)
    form.poll_name = poll.name
    form.persona = poll.persona
    form.question = poll.question
    form.answer = poll.answer
    form.selected_persona = poll.docs
    form.selected_completions = poll.completions

    for clause in problems:
        st.toast(clause.msg)


def _update(poll: PulseConfig) -> None:
    if attempt(app.save_poll, poll):
        notify("Poll updated.")
        st.rerun()


@st.dialog("Save poll", width="small")
def _save_as() -> None:
    st.text_input(label="Poll name", key=form.key("new_poll_name"))
    st.button("Save", on_click=_create)  # always enabled: the click itself carries the typed name

    if form.saved:
        st.rerun()  # close the dialog
    elif form.save_error:
        st.error(form.save_error)


def _create() -> None:
    """The dialog's on_click: reads the name typed at click time, and may set the polls selectbox's key."""
    poll = replace(draft_poll(), name=(form.new_poll_name or "").strip())
    try:
        app.save_poll(poll)
    except Blocked as blocked:
        form.save_error = blocked.clause.msg
        return

    form.saved, form.poll_name, form.selected_task = True, poll.name, poll.name
    notify("Poll saved.")


@st.dialog("Run poll", width="large")
def _run(name: str) -> None:
    saved, _ = app.load_poll(name)
    st.info(saved.question)
    if warning := app.unsaved_changes(name, draft_poll()):
        st.caption(warning.msg)

    with st.spinner(f"Running {name} poll"):
        results = app.run_poll(name)

    notify(f"Run completed for poll '{name}' with model '{results.model}'")
    st.rerun()
