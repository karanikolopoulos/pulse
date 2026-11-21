from fakes import FakeModel

from pulse.services.ranking import Ranker


def test_rankings_split_groups():
    ranker = Ranker(model=FakeModel(), chat=[], group_a=["the Democrat"], group_b=["Trump"])

    a, b = ranker.rankings

    assert list(a.index) == ["the Democrat"]
    assert list(b.index) == ["Trump"]
    assert a["in_elbow"].tolist() == [[True, True]]  # rank 1 is inside the fake's elbow of 3
