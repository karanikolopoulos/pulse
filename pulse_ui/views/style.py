from enum import StrEnum
from collections.abc import Callable

import pandas as pd

from pandas.io.formats.style import Styler


class Color(StrEnum):
    A = "#a4c2f4"  # group A in the results tables
    B = "#ea9999"  # group B in the results tables
    CHART_A = "#2563EB"
    CHART_B = "#DC2626"
    IN_ELBOW = "lightgreen"  # a completion token that ranks inside the model's elbow
    OUT_OF_ELBOW = "lightcoral"


def styler(
    df: pd.DataFrame | Styler,
    subset: list[str] | None = None,
    a_color: str = Color.A,
    b_color: str = Color.B,
    cond: Callable = lambda x: x >= 0,
) -> Styler:
    """Colours the cells of `subset` by group A/B; the text of coloured cells is black, so it reads on any theme."""

    def _fn(x):  # style condition for data cells
        color = a_color if cond(x) else b_color
        return f"background-color: {color}; color: black"

    return align(df.style.map(_fn, subset=pd.IndexSlice[:, subset]))


def align(styler: Styler) -> Styler:
    """Centres headers and cells and left-aligns row labels; colours come from the theme."""
    return styler.set_table_styles(
        [
            {"selector": "th.blank", "props": [("text-align", "center")]},
            {"selector": "th.row_heading", "props": [("text-align", "left")]},
            {"selector": "th.col_heading", "props": [("text-align", "center")]},
            {"selector": "td > div", "props": [("text-align", "center")]},
        ],
        overwrite=False,
    )
