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
    """Each group's prediction, mean and SE beside its 95% interval; a click on a group opens its completions' scores
    beneath it, on the same axis, and a second click closes them.

    `rows` hold group, prediction, mean, se, low, high and actual (se and actual may be None), the color of the
    predicted group, and completions: alias, score, a and b wording, prediction and color
    (all but the wording may be None).
    """
    _COMPONENT(key=key, data={"rows": rows})
    st.caption(
        "Dot and line: mean and 95% interval over completions. Star: real vote-share difference. "
        "Click a group for its score per completion.",
        text_alignment="center",
    )
