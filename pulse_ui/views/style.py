from enum import StrEnum

from pandas.io.formats.style import Styler

ROW_HEIGHT = 32  # px per row of the inspector's dataframes, the header row included
DATAFRAME_BORDER = 3  # px a dataframe adds around its rows


class Color(StrEnum):
    A = "#a4c2f4"  # group A in the results
    B = "#ea9999"  # group B in the results
    IN_ELBOW = "lightgreen"  # a completion token that ranks inside the model's elbow
    OUT_OF_ELBOW = "lightcoral"


def fitted_height(space: int, rows: int) -> int:
    """A dataframe's height that shows whole rows only: its header and as many of its `rows` as fit in `space` px."""
    shown = min(rows + 1, (space - DATAFRAME_BORDER) // ROW_HEIGHT)
    return shown * ROW_HEIGHT + DATAFRAME_BORDER


def align(styler: Styler) -> Styler:
    """Centres headers and cells and left-aligns row labels, all in black."""
    return styler.set_table_styles(
        [
            {"selector": "th, td", "props": [("color", "black")]},
            {"selector": "th.blank", "props": [("text-align", "center")]},
            {"selector": "th.row_heading", "props": [("text-align", "left")]},
            {"selector": "th.col_heading", "props": [("text-align", "center")]},
            {"selector": "td > div", "props": [("text-align", "center")]},
        ],
        overwrite=False,
    )
