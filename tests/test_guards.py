import pandas as pd

from pulse.domain.poll import PollTables, PulseConfig
from pulse.domain.guards import (
    RunGuards,
    PollGuards,
    SaveGuards,
    StoredTables,
    ExploreGuards,
    RankingGuards,
    NewTableGuards,
    ConnectionState,
    TableDataGuards,
    ConnectionGuards,
    UnsavedChangesGuards,
)

POLL = PulseConfig(
    persona="You are a voter.", question="Who?", answer="I will vote for", tables=PollTables(completions="elections")
)
TEMPLATE = PulseConfig(**{**vars(POLL), "persona": "You are {{ persona }}."})
NO_PERSONA = PulseConfig(**{**vars(POLL), "persona": None})

CONNECTED = ConnectionState(connected=True, model="m", chat_template=True)
STORED = StoredTables(personas=[], completions=["elections"])


def test_poll_guards():
    assert PollGuards(POLL).passes
    assert not PollGuards(TEMPLATE).passes  # a template needs a personas table


def test_broken_template_is_reported_not_raised():
    broken = PulseConfig(**{**vars(POLL), "persona": "You are {{ persona"})
    for guards in (PollGuards(broken), ExploreGuards(CONNECTED, broken), RankingGuards(CONNECTED, broken, STORED)):
        assert [clause.code for clause in guards.errors] == ["INVALID_TEMPLATE"]


def test_inspector_guards():
    assert not ExploreGuards(CONNECTED, TEMPLATE).passes
    assert not RankingGuards(CONNECTED, TEMPLATE, STORED).passes
    assert ExploreGuards(CONNECTED, NO_PERSONA).passes
    assert RankingGuards(CONNECTED, NO_PERSONA, STORED).passes  # the no-persona baseline


def test_connection_guards():
    assert ConnectionGuards(CONNECTED).passes
    assert not ConnectionGuards(ConnectionState(connected=False, model=None, chat_template=False)).passes


def test_run_guards():
    assert RunGuards(CONNECTED, POLL, STORED).passes
    assert RunGuards(CONNECTED, None, STORED).first_error.code == "NO_POLL_SELECTED"
    assert RunGuards(CONNECTED, POLL, StoredTables([], [])).first_error.code == "COMPLETIONS_NOT_FOUND"


def test_new_table_guards():
    table = pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]})
    assert NewTableGuards("completions", "elections", table, existing=[]).passes
    assert [c.code for c in NewTableGuards("completions", "../x", table, existing=[]).errors][:1] == ["INVALID_NAME"]
    assert [c.code for c in NewTableGuards("completions", "elections", table, existing=["elections"]).errors] == [
        "TABLE_EXISTS"
    ]
    assert not NewTableGuards("completions", "new", table[["A"]], existing=[]).passes
    assert not NewTableGuards("completions", "Elections", table, existing=["elections"]).passes


def test_row_labels_are_unique():
    completions = pd.DataFrame({"A": ["x", "X"], "B": ["y", "Y"], "alias": ["(x/y)", "(X/Y)"]})
    assert TableDataGuards("completions", completions).passes  # aliases differing only in case are distinct
    repeated = completions.assign(alias=["x/y", "x/y"])
    assert TableDataGuards("completions", repeated).first_error.msg.endswith("used more than once: x/y.")

    personas = pd.DataFrame({"group": ["Men", "Men"], "persona": ["a male voter", "a man"]})
    assert TableDataGuards("personas", personas).first_error.msg == (
        "Each persona needs its own group; used more than once: Men."
    )


def test_save_guards():
    edited = PulseConfig(**{**vars(POLL), "question": "Who now?"})
    assert SaveGuards(POLL, saved=None).passes
    assert [c.code for c in SaveGuards(POLL, saved=POLL).errors] == ["NO_CHANGES"]
    assert SaveGuards(edited, saved=POLL).passes
    assert UnsavedChangesGuards(edited, saved=POLL).first_warning.code == "UNSAVED_CHANGES"
    assert UnsavedChangesGuards(edited, saved=None).first_warning is None
