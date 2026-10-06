"""Polling page: the poll form on the left, and an inspector on the right that ranks its completions or
samples the model's next tokens."""

import streamlit as st

from pulse_ui.session import analysis
from pulse_ui.components import tables, ranking, poll_form, shortcuts, next_token

HEIGHT = 800
VIEWS = ("Rank", "Next token")

if st.query_params.get("debug") == "True":
    st.sidebar.write(poll_form.draft_poll())

shortcuts.activate()
rank_now = shortcuts.pressed("rank")
# set before the control renders: Ctrl+R switches to ranking, and the first run gets the default view
analysis.view = "Rank" if rank_now else analysis.view

# headers in their own row, bottom-aligned so the title text and the view switch line up
title_col, switch_col = st.columns(2, vertical_alignment="bottom")
title_col.subheader("Create a poll")
view = switch_col.segmented_control(
    "Inspector", VIEWS, required=True, label_visibility="collapsed", **analysis.bind("view")
)
task_col, inspect_col = st.columns(2)
task_cont = task_col.container(border=True, height=HEIGHT)
inspect_cont = inspect_col.container(border=True, height=HEIGHT)

with task_cont:
    poll_form.selector()
    poll_form.prompts()  # fragment
with task_cont.container(border=True):
    tables.completions()  # fragment

with inspect_cont:
    if view == "Rank":
        ranking.show(rank_now=rank_now)
    else:
        next_token.show()

if shortcuts.pressed("save"):
    poll_form.save()
if shortcuts.pressed("run"):
    poll_form.run()

_, cap = inspect_col.columns((2.75, 1))
cap.caption("Press Ctrl+K to open the legend")
