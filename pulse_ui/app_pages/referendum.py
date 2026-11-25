"""Polling page: the poll form on the left, and an inspector on the right that ranks its completions or
samples the model's next tokens. Each part is a fragment, so interacting with one reruns only that part."""

import streamlit as st

from pulse_ui.components import debug, inspector, poll_form, connection

HEIGHT = 705

with st.sidebar:
    connection.show()

if debug.enabled():
    debug.panel()

# headers in their own row, bottom-aligned so the title text and the view switch line up
title_col, switch_col = st.columns(2, vertical_alignment="bottom")
title_col.subheader("Create a poll")
with switch_col:
    inspector.switch()

task_col, inspect_col = st.columns(2)
with task_col.container(border=True, height=HEIGHT, gap=None):
    poll_form.editor()
with inspect_col:
    inspector.panel(height=HEIGHT)
