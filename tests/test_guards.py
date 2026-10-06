from pulse.domain.poll import PulseConfig
from pulse.domain.guards import PollGuards, ExploreGuards, RankingGuards, ConnectionGuards

POLL = PulseConfig(persona="You are a voter.", question="Who?", answer="I will vote for", completions="elections")
TEMPLATE = PulseConfig(**{**vars(POLL), "persona": "You are {{ persona }}."})
NO_PERSONA = PulseConfig(**{**vars(POLL), "persona": None})


def test_poll_guards():
    assert PollGuards(POLL).passes
    assert not PollGuards(TEMPLATE).passes  # a template needs a personas table


def test_inspector_guards():
    assert not ExploreGuards(TEMPLATE).passes
    assert not RankingGuards(TEMPLATE).passes
    assert ExploreGuards(NO_PERSONA).passes
    assert not RankingGuards(NO_PERSONA).passes


def test_connection_guards():
    assert ConnectionGuards(connected=True, model="m", chat_template=True).passes
    assert not ConnectionGuards(connected=False, model=None, chat_template=False).passes
