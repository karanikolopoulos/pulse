from typing import Self
from dataclasses import dataclass

import pandas as pd

from pulse.domain.poll import PulseResults
from pulse.domain.tables import VOTE_SHARE_COLUMNS, label_column
from pulse.domain.scoring import standard_error, predicted_group, ground_truth_diff, confidence_interval


@dataclass(frozen=True)
class PollSummary:
    """A saved poll run, summarized per persona group."""

    scores: pd.DataFrame  # persona group x completion alias: P(A) - P(B)
    # per group: mean, se, its 95% interval low-high, prediction ("A"/"B"), actual
    groups: pd.DataFrame
    has_personas: bool

    @classmethod
    def from_results(cls, results: PulseResults, aliases: list[str] | None = None) -> Self:
        """Summarizes a saved run per persona group. The personas table's first column names the groups.

        Args:
            results: The saved run.
            aliases: The completion aliases to summarize, all by default.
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

        if _has_vote_shares(personas):
            pct_a, pct_b = VOTE_SHARE_COLUMNS
            groups["actual"] = ground_truth_diff(pct_a=personas[pct_a], pct_b=personas[pct_b])
        else:
            groups["actual"] = float("nan")

        return cls(scores=scores, groups=groups, has_personas=personas is not None)


def _has_vote_shares(personas: pd.DataFrame | None) -> bool:
    return personas is not None and set(VOTE_SHARE_COLUMNS).issubset(personas.columns)
