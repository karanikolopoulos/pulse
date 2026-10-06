import pandas as pd
import pytest

from pulse.domain.poll import Status, PulseConfig
from pulse.adapters.file_storage import FileStorage

COMPLETIONS = pd.DataFrame({"A": ["Biden"], "B": ["Trump"], "alias": ["lastname"]})
POLL = PulseConfig(name="poll", persona="You are a voter.", question="Who?", answer="I vote", completions="c")


@pytest.fixture
def storage(tmp_path):
    return FileStorage(root=tmp_path)


def test_storage_contract(storage):
    assert storage.add_table(kind="completions", name="c", df=COMPLETIONS) == Status.OK
    assert storage.add_table(kind="completions", name="c", df=COMPLETIONS) == Status.DUPLICATE
    assert storage.add_table(kind="completions", name="bad", df=COMPLETIONS[["A"]]) == Status.INVALID_TABLE
    assert storage.add_table(kind="completions", name="../escape", df=COMPLETIONS) == Status.INVALID_NAME
    assert storage.save_poll(PulseConfig(**{**vars(POLL), "name": "a/b"})) == Status.INVALID_NAME

    assert storage.save_poll(POLL) == Status.OK
    assert storage.get_poll("poll") == POLL
    assert storage.delete_poll("poll") == Status.OK
    assert storage.poll_names() == []
