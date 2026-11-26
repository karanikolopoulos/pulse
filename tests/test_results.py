import pytest

from pulse.domain.poll import PulseResults
from pulse.services.results import PollSummary


def test_summarize_per_persona_group():
    results = PulseResults(
        task="poll",
        model="m",
        metrics=[{"x": 0.2, "y": 0.6}, {"x": -0.5, "y": -0.1}],
        dataset={
            "personas": [
                {"group": "Men", "persona": "a man", "A pct": 0.4, "B pct": 0.6},
                {"group": "Women", "persona": "a woman", "A pct": 0.6, "B pct": 0.4},
            ],
            "completions": {"A": ["a", "b"], "B": ["c", "d"], "alias": ["x", "y"]},
        },
    )

    groups = PollSummary.from_results(results).groups

    assert groups["mean"].tolist() == pytest.approx([0.4, -0.3])
    assert groups["se"].tolist() == pytest.approx([0.2, 0.2])  # sample std of 2 values / sqrt(2)
    assert groups["low"].tolist() == pytest.approx([0.008, -0.692])  # mean - 1.96 * SE
    assert groups["high"].tolist() == pytest.approx([0.792, 0.092])
    assert groups["prediction"].tolist() == ["A", "B"]
