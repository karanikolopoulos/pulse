import math

import pandas as pd
import pytest

from pulse.domain.scoring import elbow_rank, within_elbow, norm_prob_diff, confidence_interval


def test_norm_prob_diff_favors_the_likelier_group():
    a_wins, tie = norm_prob_diff([-1.0, -3.0], [-2.0, -3.0])
    assert a_wins > 0
    assert tie == pytest.approx(0.0)


def test_elbow_rank():
    logprobs = [math.log(0.5), math.log(0.3), math.log(0.2)]  # cumulative 0.5, 0.8, 1.0
    assert elbow_rank(logprobs, min_p=0.75) == 2


def test_within_elbow():
    assert within_elbow(ranks=[1, 5, 2], elbows=[2, 3, 2]) == [True, False, True]


def test_confidence_interval_stays_inside_the_scale():
    low, high = confidence_interval(mean=pd.Series([0.9, 0.0]), se=pd.Series([0.1, 0.1]))
    assert low.tolist() == pytest.approx([0.704, -0.196])
    assert high.tolist() == pytest.approx([1.0, 0.196])  # 1.096 clipped: P(A) - P(B) is at most 1
