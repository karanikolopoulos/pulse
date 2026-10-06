import math

import pytest

from pulse.domain.scoring import elbow_rank, norm_prob_diff


def test_norm_prob_diff_favors_the_likelier_group():
    a_wins, tie = norm_prob_diff([-1.0, -3.0], [-2.0, -3.0])
    assert a_wins > 0
    assert tie == pytest.approx(0.0)


def test_elbow_rank():
    logprobs = [math.log(0.5), math.log(0.3), math.log(0.2)]  # cumulative 0.5, 0.8, 1.0
    assert elbow_rank(logprobs, min_p=0.75) == 2
