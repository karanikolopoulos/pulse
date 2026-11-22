"""Polling page: the poll form on the left, and an inspector on the right that ranks its completions or
samples the model's next tokens. Each part is a fragment, so interacting with one reruns only that part."""

import streamlit as st

from pulse_ui.session import analysis
from pulse_ui.components import persona, inspector, poll_form, shortcuts

HEIGHT = 705  # with the rows above, fits ~905px of browser height without scrolling

if st.query_params.get("debug") == "True":
    st.sidebar.write(poll_form.draft_poll())

shortcuts.activate()
if shortcuts.pressed("rank"):  # set before the switch renders: Ctrl+R ranks, in the ranking view
    analysis.view = "Rank"
    analysis.rank_requested = True

# headers in their own row, bottom-aligned so the title text and the view switch line up
title_col, switch_col = st.columns(2, vertical_alignment="bottom")
with title_col.container(horizontal=True, vertical_alignment="bottom"):
    st.subheader("Create a poll", width="content")
    st.caption("Press Ctrl+K for keyboard shortcuts")
with switch_col.container(horizontal=True, vertical_alignment="center"):
    inspector.switch()
    persona.controls()

task_col, inspect_col = st.columns(2)
with task_col.container(border=True, height=HEIGHT, gap=None):
    poll_form.editor()
with inspect_col:
    inspector.panel(height=HEIGHT)

if shortcuts.pressed("save"):
    poll_form.save()
if shortcuts.pressed("run"):
    poll_form.run()
