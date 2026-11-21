import streamlit as st

from pulse_ui.session import app, results_view
from pulse.application import PollSummary
from pulse.domain.poll import PulseResults
from pulse_ui.views.results import groups_table, scores_table, prediction_chart, completions_table


@st.fragment
def show(result: PulseResults) -> None:
    """Choose the run's completions, then see its predictions and scores; choosing reruns only this summary."""
    _completions(result.completions)

    if clause := app().results.check_summarize(results_view.columns):
        st.info(clause.msg)
        return

    summary = app().results.summarize(result, aliases=results_view.columns)

    aggregated, individual = st.tabs(("Aggregated Results", "Individual Results"))
    with aggregated:
        _aggregated(summary)
    with individual:
        st.table(data=scores_table(summary))


def _completions(completions: dict[str, list[str]]) -> None:
    st.multiselect(
        label="Selected completions",
        options=completions["alias"],
        default=completions["alias"],
        **results_view.bind("columns"),  # kept when leaving and returning to the page
    )
    st.popover("All completions", width="stretch").dataframe(completions_table(completions))


def _aggregated(summary: PollSummary) -> None:
    """The predictions table, and the chart when the run has personas."""
    df_col, line_col = st.columns((0.3, 0.6), gap="large")
    df_col.table(data=groups_table(summary))

    if summary.has_personas:
        with line_col:
            _chart(summary)


def _chart(summary: PollSummary) -> None:
    st.altair_chart(
        prediction_chart(summary),
        width="stretch",
        alt="Mean P(A) minus P(B) per persona group with 95% intervals, and the real vote-share difference",
    )
    st.caption("Dot and line: mean and 95% interval over completions. Star: real vote-share difference.")
