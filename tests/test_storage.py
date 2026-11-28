import gc
import io

import fsspec
import pandas as pd
import pytest

from pulse.bootstrap import open_user_storage, open_guest_storage
from pulse.domain.poll import Status, PollTables, PulseConfig, PulseResults
from pulse.utils.paths import EXAMPLES
from pulse.domain.tables import read_table
from pulse.adapters.storage import FileStorage

COMPLETIONS = pd.DataFrame({"A": ["Biden"], "B": ["Trump"], "alias": ["lastname"]})
POLL = PulseConfig(
    name="poll", persona="You are a voter.", question="Who?", answer="I vote", tables=PollTables(completions="c")
)
# every field set, so a field the YAML mapping misses fails the round trip
FULL = PulseConfig(
    name="full",
    persona="You are {{ persona }}.",
    question="Who?",
    answer="I vote",
    tables=PollTables(personas="p", completions="c"),
)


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


def test_poll_round_trips_through_yaml(tmp_path):
    FileStorage(root=tmp_path).save_poll(FULL)
    loaded = FileStorage(root=tmp_path).get_poll("full")  # a new instance reads the file

    assert (loaded, loaded.name) == (FULL, FULL.name)


def test_an_uploaded_csv_or_json_reads_as_the_same_table():
    csv = read_table("t.csv", io.BytesIO(b"A,B,alias\nthe Dems,the GOP,the (Dems/GOP)\n"))
    json = read_table("t.json", io.BytesIO(b'[{"A": "the Dems", "B": "the GOP", "alias": "the (Dems/GOP)"}]'))
    assert csv.equals(json)


def test_deleted_results_are_gone_from_disk_and_memory(tmp_path):
    storage = FileStorage(root=tmp_path)
    storage.save_results(PulseResults(task="p", model="org/m", metrics=[{"x/y": 0.5}], dataset={}))

    assert storage.delete_results(task="p", model="org/m") is Status.OK
    assert storage.results() == []
    assert FileStorage(root=tmp_path).results() == []
    assert storage.delete_results(task="p", model="org/m") is Status.NOT_FOUND


def test_a_guest_gets_a_private_copy_of_the_examples_freed_with_its_storage():
    guests = fsspec.filesystem("memory")
    before = set(guests.ls("/guests")) if guests.exists("/guests") else set()
    guest, other = open_guest_storage(), open_guest_storage()
    assert guest.poll_names() == FileStorage(root=EXAMPLES).poll_names() != []

    name = guest.poll_names()[0]
    assert guest.delete_poll(name) == Status.OK
    assert name not in guest.poll_names()
    assert name in other.poll_names()
    assert name in FileStorage(root=EXAMPLES).poll_names()

    del guest, other
    gc.collect()
    assert set(guests.ls("/guests")) == before


def test_a_user_gets_the_examples_once_then_keeps_their_changes(tmp_path):
    first = open_user_storage("some-user_1", root=str(tmp_path))
    assert first.poll_names() == FileStorage(root=EXAMPLES).poll_names()

    name = first.poll_names()[0]
    assert first.delete_poll(name) == Status.OK
    assert name not in open_user_storage("some-user_1", root=str(tmp_path)).poll_names()
    assert name in open_user_storage("another", root=str(tmp_path)).poll_names()


@pytest.mark.parametrize("username", ["..", "../other", "a/b", "", ".hidden"])
def test_a_username_that_cant_name_a_folder_is_refused(tmp_path, username):
    with pytest.raises(ValueError):
        open_user_storage(username, root=str(tmp_path))
