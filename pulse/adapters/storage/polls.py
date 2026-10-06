"""Polls, one YAML file each under tasks/."""

from copy import copy
from typing import Final
from dataclasses import asdict

import yaml

from pulse.domain.poll import Status, PulseConfig
from pulse.domain.guards import NameGuards
from pulse.adapters.storage.files import Files

FOLDER: Final = "tasks"


class PollRepository:
    """Loads every poll at start-up and writes changes through."""

    def __init__(self, files: Files):
        self.files = files
        self._polls: dict[str, PulseConfig] = {}
        for path in files.glob(FOLDER, "*.yaml"):
            poll = PulseConfig(**yaml.safe_load(files.read(path)))
            self._polls[poll.name] = poll

    def names(self) -> list[str]:
        return list(self._polls)

    def get(self, name: str) -> PulseConfig:
        return copy(self._polls[name])

    def save(self, poll: PulseConfig) -> Status:
        """Creates or overwrites the poll named `poll.name`; refused if a saved poll has the same content."""
        if not NameGuards(poll.name).passes:
            return Status.INVALID_NAME
        if any(poll == saved for saved in self._polls.values()):
            return Status.DUPLICATE_POLL

        text = yaml.safe_dump(asdict(poll), sort_keys=False, allow_unicode=True)
        self.files.write(self._path(poll.name), text)
        self._polls[poll.name] = copy(poll)
        return Status.OK

    def delete(self, name: str) -> Status:
        if name not in self._polls:
            return Status.NOT_FOUND

        self.files.remove(self._path(name))
        del self._polls[name]
        return Status.OK

    def _path(self, name: str) -> str:
        return self.files.path(FOLDER, f"{name}.yaml")
