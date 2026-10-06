"""Completion analysis: rank the poll's completions token by token, then show Side A and Side B."""

import time

import pandas as pd
import streamlit as st

from pulse_ui.session import pulse, analysis
from pulse.application import Ranker
from pulse_ui.utils.tools import align, get_position_table
from pulse_ui.components.persona import inspected_poll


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
    if clause := pulse().check_ranking(poll):
        analysis.rankings = None
        st.warning(clause.msg)
        return

    ranker = pulse().ranker(poll)
    if ranker != analysis.ranker:  # same poll and model: reuse the computed ranking
        analysis.ranker = ranker

    analysis.rankings = _with_progress(ranker=analysis.ranker)


def _with_progress(ranker: Ranker, delay: float = 0.5) -> tuple[pd.DataFrame, pd.DataFrame]:
    pbar = st.progress(0, text="")
    _step(pbar, value=0.0, text="Ranking completions.", delay=delay)
    _step(pbar, value=0.2, text="Scoring completions.", delay=delay)
    _ = ranker.sequences  # trigger cached property
    _step(pbar, value=0.5, text="Calculating elbows.", delay=delay)
    _ = ranker.elbows  # trigger cached property
    _step(pbar, value=0.8, text="Gathering metrics.", delay=delay)
    rankings = ranker.rankings  # trigger cached property
    _step(pbar, value=1.0, text="Rankings complete.", delay=delay)
    pbar.empty()
    return rankings


def _step(p_bar, value: float, text: str, delay: float = 0.0) -> None:
    p_bar.progress(value=value, text=text)
    time.sleep(delay)


def _side(title: str, rankings: pd.DataFrame) -> None:
    st.markdown(f"**{title}**", text_alignment="center")
    with st.container(border=False, height=350):
        st.table(align(get_position_table(rankings=rankings)))
