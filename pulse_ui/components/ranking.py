"""Completion analysis: rank the poll's completions token by token, then show Side A and Side B."""

import time

import pandas as pd
import streamlit as st

from pulse_ui.session import app, analysis
from pulse.application import Ranker
from pulse_ui.views.ranking import position_table
from pulse_ui.components.persona import inspected_poll

STEP_SECONDS = 0.5  # the least each ranking step stays on screen, so even a cached ranking steps through


def show() -> None:
    """Ranks on the Rank button or Ctrl+R, then shows the latest rankings."""
    with st.container(horizontal=True, vertical_alignment="center"):
        clicked = st.button("Rank", icon=":material/leaderboard:", key="rank_completions")
        st.caption("or press Ctrl+R")

    requested = analysis.rank_requested
    analysis.rank_requested = False
    if clicked or requested:
        _rank()

    if rankings := analysis.rankings:
        A_df, B_df = rankings
        _side(title="Side A", rankings=A_df)
        _side(title="Side B", rankings=B_df)


def _rank() -> None:
    poll = inspected_poll()
    if clause := app().inspection.check_ranking(poll):
        analysis.rankings = None
        st.warning(clause.msg)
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


def _side(title: str, rankings: pd.DataFrame) -> None:
    st.markdown(f"**{title}**", text_alignment="center")
    with st.container(border=False, height=255):
        st.table(position_table(rankings))
