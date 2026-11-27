"""Summaries of saved poll runs: per-group means, uncertainty, predictions and real-world comparison."""

from typing import Self
from dataclasses import dataclass

import pandas as pd

from pulse.domain.poll import PulseResults
from pulse.domain.tables import label_column
from pulse.domain.scoring import standard_error, predicted_group, ground_truth_diff, confidence_interval


@dataclass(frozen=True)
class PollSummary:
    scores: pd.DataFrame  # persona group x completion alias: P(A) - P(B)
    # per group: mean, se, its 95% interval low-high, prediction ("A"/"B"), actual (from vote shares, NaN if unknown)
    groups: pd.DataFrame
    has_personas: bool

    @classmethod
    def from_results(cls, results: PulseResults, aliases: list[str] | None = None) -> Self:
        """Scores of the given completion aliases (all by default), summarized per persona group.

        The personas table's first column labels each group (e.g. "group" or "state"); a poll without
        personas is a single group named after the poll. Real vote shares come from "A pct"/"B pct".
        """
        personas = pd.DataFrame(results.personas) if results.personas else None
        if personas is not None:
            column = label_column("personas", personas.columns)
            index = pd.Index(personas[column], name=column)
        else:
            index = pd.Index([results.task])

        scores = pd.DataFrame(results.metrics, index=index)
        if aliases is not None:
            scores = scores[aliases]

        mean, se = scores.mean(axis=1), standard_error(scores)
        low, high = confidence_interval(mean, se)
        groups = pd.DataFrame(
            {
                "mean": mean,
                "se": se,
                "low": low,
                "high": high,
                "prediction": mean.map(predicted_group),
            }
        )

        if personas is not None and {"A pct", "B pct"}.issubset(personas.columns):
            groups["actual"] = ground_truth_diff(pct_a=personas["A pct"], pct_b=personas["B pct"])
        else:
            groups["actual"] = float("nan")

        return cls(scores=scores, groups=groups, has_personas=personas is not None)
