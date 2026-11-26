import streamlit as st

from pulse_ui.session import app, results_view
from pulse.domain.poll import PulseResults
from pulse_ui.utils.tools import Icon
from pulse_ui.utils.notify import notify, attempt


def picker(saved: list[PulseResults]) -> PulseResults | None:
    """The run the model and task selectboxes choose, or None if there are no runs."""
    model = st.selectbox("Select model", sorted({r.model for r in saved}))
    tasks = {r.task: r for r in saved if r.model == model}
    task = st.selectbox("Select task", sorted(tasks))
    if task is None:
        return None

    if task != results_view.task:
        results_view.task = task
        results_view.columns = list(tasks[task].completions["alias"])  # select all completions of the new task

    return tasks.get(task)


def delete_button(result: PulseResults) -> None:
    """Deletes the chosen run's results, after a confirmation."""
    if st.button("Delete results", type="primary", icon=Icon.delete, width="stretch"):
        _delete(result)


@st.dialog("Delete results", width="small", on_dismiss=st.rerun)
def _delete(result: PulseResults) -> None:
    st.error(f"Delete the results of '{result.task}' on '{result.model}'?")
    if st.button("Confirm") and attempt(app().results.delete, result, show=st.error):
        notify(f"Deleted the results of '{result.task}' on '{result.model}'")
        st.rerun()
