import pandas as pd
import pytest

from fakes import FakeModel, FakeServer

from pulse.bootstrap import bootstrap
from pulse.application import Blocked
from pulse.domain.poll import PollTables, PulseConfig
from pulse.adapters.storage import FileStorage

POLL = PulseConfig(
    name="p", persona="You are a voter.", question="Who?", answer="I vote", tables=PollTables(completions="c")
)


def test_use_cases_are_guarded(tmp_path):
    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=lambda url, token: FakeServer())
    pulse.tables.add(kind="completions", name="c", df=pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]}))
    pulse.polls.save(POLL)

    with pytest.raises(Blocked):
        pulse.polls.run("p")  # not connected yet
    with pytest.raises(ConnectionError):
        pulse.connection.use_model("fake")

    pulse.connection.connect("http://server")
    model = pulse.connection.use_model(pulse.connection.models[0])

    reports = []
    assert pulse.polls.run("p", progress=reports.append, batch_size=8).metrics == [{"x/y": 0.5}]
    assert isinstance(model, FakeModel) and model.batch_size == 8
    assert [(p.stage, p.done, p.total) for p in reports] == [("Polling", 0, 1), ("Polling", 1, 1)]
    assert len(pulse.results.saved()) == 1

    pulse.tables.delete(kind="completions", name="c")
    assert pulse.polls.check_run("p").code == "COMPLETIONS_NOT_FOUND"
    assert pulse.inspection.check_ranking(POLL).code == "COMPLETIONS_NOT_FOUND"


def test_refused_write_is_blocked(tmp_path):
    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=lambda url, token: FakeServer())
    pulse.tables.add(kind="completions", name="c", df=pd.DataFrame({"A": ["x"], "B": ["y"], "alias": ["x/y"]}))
    pulse.polls.save(POLL)

    with pytest.raises(Blocked) as refused:
        pulse.polls.save(PulseConfig(**{**vars(POLL), "name": "clone"}))  # same content as "p"
    assert refused.value.clause.code == "STORAGE_REFUSED"


def test_ping_answers_without_connecting(tmp_path):
    def connect(url, token):
        if url != "http://server":
            raise ConnectionError(f"No server is answering at {url}.")
        return FakeServer()

    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=connect)

    assert pulse.connection.ping("http://server") >= 0
    assert not pulse.connection.is_connected
    with pytest.raises(ConnectionError, match="No server is answering"):
        pulse.connection.ping("http://nowhere")


def test_dropping_the_model_keeps_the_server(tmp_path):
    pulse = bootstrap(storage=FileStorage(root=tmp_path), connect=lambda url, token: FakeServer())
    pulse.connection.connect("http://server")
    pulse.connection.use_model("fake")

    pulse.connection.drop_model()

    assert pulse.connection.model is None
    assert pulse.connection.is_connected
