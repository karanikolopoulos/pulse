from enum import StrEnum

from pandas.io.formats.style import Styler


class Color(StrEnum):
    A = "#a4c2f4"  # group A in the results
    B = "#ea9999"  # group B in the results
    IN_ELBOW = "lightgreen"  # a completion token that ranks inside the model's elbow
    OUT_OF_ELBOW = "lightcoral"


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
