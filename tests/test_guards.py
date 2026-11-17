import pandas as pd

from pulse.domain.poll import PollTables, PulseConfig
from pulse.domain.guards import (
    PollGuards,
    ExploreGuards,
    RankingGuards,
    NewTableGuards,
    SavedPollGuards,
    ConnectionGuards,
)

POLL = PulseConfig(
    persona="You are a voter.", question="Who?", answer="I will vote for", tables=PollTables(completions="elections")
)
TEMPLATE = PulseConfig(**{**vars(POLL), "persona": "You are {{ persona }}."})
NO_PERSONA = PulseConfig(**{**vars(POLL), "persona": None})


def test_poll_guards():
    assert PollGuards(POLL).passes
    assert not PollGuards(TEMPLATE).passes  # a template needs a personas table


def test_broken_template_is_reported_not_raised():
    broken = PulseConfig(**{**vars(POLL), "persona": "You are {{ persona"})
    for guards in (PollGuards, ExploreGuards, RankingGuards):
        assert [clause.code for clause in guards(broken).errors] == ["INVALID_TEMPLATE"]


def test_inspector_guards():
    assert not ExploreGuards(TEMPLATE).passes
    assert not RankingGuards(TEMPLATE).passes
    assert ExploreGuards(NO_PERSONA).passes
    assert RankingGuards(NO_PERSONA).passes  # the no-persona baseline


def test_connection_guards():
    assert ConnectionGuards(connected=True, model="m", chat_template=True).passes
    assert not ConnectionGuards(connected=False, model=None, chat_template=False).passes


def test_new_table_guards():
    table = pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]})
    assert NewTableGuards("completions", "elections", table, existing=[]).passes
    assert [c.code for c in NewTableGuards("completions", "../x", table, existing=[]).errors][:1] == ["INVALID_NAME"]
    assert [c.code for c in NewTableGuards("completions", "elections", table, existing=["elections"]).errors] == [
        "TABLE_EXISTS"
    ]
    assert not NewTableGuards("completions", "new", table[["A"]], existing=[]).passes
    assert not NewTableGuards("completions", "Elections", table, existing=["elections"]).passes


def test_saved_poll_guards():
    edited = PulseConfig(**{**vars(POLL), "question": "Who now?"})
    assert [c.code for c in SavedPollGuards(POLL, POLL).errors] == ["NO_CHANGES"]
    assert SavedPollGuards(edited, POLL).passes
    assert not SavedPollGuards(edited, POLL).in_sync.ok
