import pandas as pd
import pytest

from fakes import FakeServer

from pulse.bootstrap import bootstrap
from pulse.application import Blocked
from pulse.domain.poll import PollTables, PulseConfig
from pulse.adapters.storage import FileStorage

POLL = PulseConfig(
    name="p", persona="You are a voter.", question="Who?", answer="I vote", tables=PollTables(completions="c")
)


def test_use_cases_are_guarded(tmp_path):
    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=lambda url, token: FakeServer())
    pulse.add_table(kind="completions", name="c", df=pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]}))
    pulse.save_poll(POLL)

    with pytest.raises(Blocked):
        pulse.run_poll("p")  # not connected yet
    with pytest.raises(ConnectionError):
        pulse.use_model("fake")

    pulse.connect("http://server")
    pulse.use_model(pulse.models[0])

    assert pulse.run_poll("p").metrics == [{"x/y": 0.5}]
    assert len(pulse.results()) == 1

    pulse.delete_table(kind="completions", name="c")
    assert pulse.check_run("p").code == "COMPLETIONS_NOT_FOUND"
    assert pulse.check_ranking(POLL).code == "COMPLETIONS_NOT_FOUND"


def test_refused_write_is_blocked(tmp_path):
    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=lambda url, token: FakeServer())
    pulse.add_table(kind="completions", name="c", df=pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]}))
    pulse.save_poll(POLL)

    with pytest.raises(Blocked) as refused:
        pulse.save_poll(PulseConfig(**{**vars(POLL), "name": "clone"}))  # same content as "p"
    assert refused.value.clause.code == "STORAGE_REFUSED"
