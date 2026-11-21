from enum import StrEnum

import altair as alt
import pandas as pd

from pandas.io.formats.style import Styler

from pulse.application import PollSummary
from pulse_ui.views.style import Color, styler

GROUP_COLORS = {"A": Color.CHART_A, "B": Color.CHART_B}
ROW_HEIGHT = 32  # roughly one results-table row, so each group gets room for its label
AXIS_PADDING = 0.15  # room beyond ±1 on the x axis, so clamped marks sit inside the plot
# five-pointed star as a Vega SVG path, in the unit square
STAR = "M0,-1L0.29,-0.4L0.95,-0.31L0.47,0.15L0.59,0.81L0,0.5L-0.59,0.81L-0.47,0.15L-0.95,-0.31L-0.29,-0.4Z"


class Latex(StrEnum):
    diff = r"$\overline{\mathrm{diff}}$"


def completions_table(completions: dict[str, list[str]]) -> pd.DataFrame:
    """Each completion's alias, and its group A and group B wording."""
    return pd.DataFrame(
        {
            "Alias": completions["alias"],
            "Group A": completions["A"],
            "Group B": completions["B"],
        }
    )


def groups_table(summary: PollSummary) -> Styler:
    """Prediction, mean and SE per persona group, coloured by the predicted group."""
    groups = summary.groups.rename(index=_escape_dollar)
    table = pd.DataFrame(
        {
            "pred": groups["prediction"],
            Latex.diff: groups["mean"].round(3).astype(str),
            "SE": groups["se"].round(4).astype(str),
        }
    ).rename_axis("Target Group")
    return styler(df=table, subset=["pred"], cond=lambda x: x == "A")


def scores_table(summary: PollSummary) -> Styler:
    """Each completion's P(A) - P(B) per persona group, coloured by the group it favours."""
    scores = summary.scores.rename(index=_escape_dollar)
    return styler(df=scores, subset=list(scores.columns))


def prediction_chart(summary: PollSummary) -> alt.LayerChart:
    """Mean and 95% interval per group, coloured by the predicted group; a star marks the real difference.

    The labels go as they are: only markdown tables need `$` escaped.
    """
    groups = summary.groups
    data = pd.DataFrame(
        {
            "group": groups.index.astype(str),
            "mean": groups["mean"],
            "low": groups["low"],
            "high": groups["high"],
            "se": groups["se"],
            "prediction": groups["prediction"],
            "actual": groups["actual"],
        }
    )

    y = alt.Y(
        "group:N",
        sort=list(data["group"]),
        title=None,
        axis=alt.Axis(labelOverlap=False, labelLimit=220),  # Vega would otherwise drop every other label
    )
    x_scale = alt.Scale(domain=[-1 - AXIS_PADDING, 1 + AXIS_PADDING], nice=False)  # room so ±1 marks aren't cut
    color = alt.Color(
        "prediction:N",
        scale=alt.Scale(domain=list(GROUP_COLORS), range=list(GROUP_COLORS.values())),
        legend=alt.Legend(title="Predicted group", orient="top"),
    )
    tooltip = [
        alt.Tooltip("group:N", title="Group"),
        alt.Tooltip("prediction:N", title="Predicted"),
        alt.Tooltip("mean:Q", title="Mean P(A) − P(B)", format="+.3f"),
        alt.Tooltip("se:Q", title="SE", format=".4f"),
        alt.Tooltip("actual:Q", title="Actual difference", format="+.3f"),
    ]

    base = alt.Chart(data).encode(y=y)
    zero = (
        alt.Chart(pd.DataFrame({"x": [0]}))
        .mark_rule(strokeDash=[4, 4], opacity=0.6)
        .encode(x=alt.X("x:Q", scale=x_scale))
    )
    interval = base.mark_rule(strokeWidth=2, clip=True).encode(
        x=alt.X("low:Q", scale=x_scale), x2="high:Q", color=color
    )
    mean = base.mark_circle(size=80, opacity=1).encode(
        x=alt.X(
            "mean:Q",
            scale=x_scale,
            axis=alt.Axis(
                values=[-1, 0, 1],
                grid=False,  # a gridline at ±1 would read as the plot edge
                domain=True,  # the axis line spans the padded range
                format="d",
                labelExpr="datum.value > 0 ? '+' + datum.label : datum.label",
                title="Mean P(A) − P(B)  (A > 0 > B)",
            ),
        ),
        color=color,
        tooltip=tooltip,
    )
    layers = [zero, interval, mean]

    if data["actual"].notna().any():
        actual = base.mark_point(shape=STAR, size=120, filled=True, color="gray", opacity=0.7).encode(
            x=alt.X("actual:Q", scale=x_scale), tooltip=tooltip
        )
        layers.append(actual)

    return alt.layer(*layers).properties(height=ROW_HEIGHT * len(data))


def _escape_dollar(label):
    """Two `$` in a label would start LaTeX math in markdown tables."""
    if isinstance(label, str) and label.count("$") >= 2:  # noqa: PLR2004
        return label.replace("$", r"\$")
    return label
