from pathlib import Path

import streamlit as st

_HERE = Path(__file__).parent

_COMPONENT = st.components.v2.component(
    "forest_plot",
    html=(_HERE / "index.html").read_text(),
    css=(_HERE / "style.css").read_text(),
    js=(_HERE / "index.js").read_text(),
)


def forest_plot(rows: list[dict], *, key: str) -> None:
    """Each group's mean and 95% interval. Clicking a group shows its completions' scores.

    Args:
        rows: One per group, with its summary and its completions.
        key: The component's key.
    """
    _COMPONENT(key=key, data={"rows": rows})
    st.caption(
        "Dot and line: mean and 95% interval over completions. Star: real vote-share difference. "
        "Click a group for its score per completion.",
        text_alignment="center",
    )
