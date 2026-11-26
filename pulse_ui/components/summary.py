import streamlit as st

from pulse_ui.session import app, results_view
from pulse.domain.poll import PulseResults
from pulse_ui.views.results import forest_rows
from pulse_ui.widgets.forest_plot import forest_plot


@st.fragment
def show(result: PulseResults) -> None:
    """Choose the run's completions, then see its predictions and scores; choosing reruns only this summary."""
    _completions(result.completions)

    if clause := app().results.check_summarize(results_view.columns):
        st.info(clause.msg)
        return

    summary = app().results.summarize(result, aliases=results_view.columns)
    forest_plot(forest_rows(summary, result.completions), key="forest_plot")


def _completions(completions: dict[str, list[str]]) -> None:
    st.multiselect(
        label="Selected completions",
        options=completions["alias"],
        **results_view.bind("columns"),  # kept when leaving and returning to the page
    )
