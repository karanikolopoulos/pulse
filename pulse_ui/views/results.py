import pandas as pd

from pulse.application import PollSummary
from pulse.domain.scoring import predicted_group
from pulse_ui.views.style import Color

GROUP_COLORS = {"A": Color.A, "B": Color.B}


def forest_rows(summary: PollSummary, completions: dict[str, list[str]]) -> list[dict]:
    """Per persona group: prediction, mean, SE, 95% interval and real difference in its predicted group's color,
    and each completion's score with its group A and group B wording."""
    wording = dict(zip(completions["alias"], zip(completions["A"], completions["B"], strict=True), strict=True))
    return [
        {
            "group": str(group),
            "prediction": row["prediction"],
            "mean": float(row["mean"]),
            "se": _number(row["se"]),
            "low": _number(row["low"]),
            "high": _number(row["high"]),
            "actual": _number(row["actual"]),
            "color": GROUP_COLORS[row["prediction"]],
            "completions": [
                _completion(alias, score, *wording[alias])
                for alias, score in zip(scores.index.astype(str), scores, strict=True)
            ],
        }
        for (group, row), (_, scores) in zip(summary.groups.iterrows(), summary.scores.iterrows(), strict=True)
    ]


def _completion(alias: str, score: float, a: str, b: str) -> dict:
    value = _number(score)
    prediction = None if value is None else predicted_group(value)
    color = None if prediction is None else GROUP_COLORS[prediction]
    return {"alias": alias, "score": value, "a": a, "b": b, "prediction": prediction, "color": color}


def _number(value: float) -> float | None:
    """JSON has no NaN."""
    return None if pd.isna(value) else float(value)
