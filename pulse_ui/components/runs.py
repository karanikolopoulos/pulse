import streamlit as st

from pulse_ui.session import results_view
from pulse.domain.poll import PulseResults


def picker(saved: list[PulseResults]) -> PulseResults | None:
    """The run the model and task selectboxes choose, or None if there are no runs."""
    model = st.selectbox("Select model", sorted({r.model for r in saved}))
    tasks = {r.task: r for r in saved if r.model == model}
    task = st.selectbox("Select task", sorted(tasks))

    if task != results_view.task:
        results_view.task = task
        results_view.columns = list(tasks[task].completions["alias"])  # select all completions of the new task

    return tasks.get(task)
