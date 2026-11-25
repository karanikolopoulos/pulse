"""Completion analysis: rank the poll's completions token by token, then show Side A and Side B."""

import time

import pandas as pd
import streamlit as st

from pulse_ui.session import app, analysis
from pulse.application import Ranker
from pulse_ui.views.style import ROW_HEIGHT, fitted_height
from pulse_ui.views.ranking import position_table
from pulse_ui.components.persona import inspected_poll

STEP_SECONDS = 0.5  # the least each ranking step stays on screen, so even a cached ranking steps through
OVERHEAD = 176  # px of the panel taken by the Inspect row, the side titles and spacing, measured in the browser


def show(inspect: bool, height: int) -> None:
    """Ranks when inspected, then shows the latest rankings, the two sides sharing the panel's `height`."""
    if inspect:
        _rank()

    if rankings := analysis.rankings:
        A_df, B_df = rankings
        side = (height - OVERHEAD) // 2
        _side(title="Side A", rankings=A_df, space=side)
        _side(title="Side B", rankings=B_df, space=side)


def _rank() -> None:
    poll = inspected_poll()
    if clause := app().inspection.check_ranking(poll):
        analysis.rankings = None
        st.error(clause.msg)
        return

    analysis.rankings = _with_progress(ranker=app().inspection.ranker(poll))


def _with_progress(ranker: Ranker) -> tuple[pd.DataFrame, pd.DataFrame]:
    bar, shown = st.progress(0.0), 0.0
    for progress in ranker.steps():
        time.sleep(max(0.0, STEP_SECONDS - (time.perf_counter() - shown)))
        bar.progress(progress.fraction, text=progress.stage)
        shown = time.perf_counter()
    time.sleep(STEP_SECONDS)
    bar.empty()
    return ranker.rankings


def _side(title: str, rankings: pd.DataFrame, space: int) -> None:
    st.markdown(f"**{title}**", text_alignment="center")
    st.dataframe(
        position_table(rankings),
        height=fitted_height(space, len(rankings)),
        row_height=ROW_HEIGHT,
        hide_index=True,
    )
