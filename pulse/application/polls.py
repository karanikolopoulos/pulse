from dataclasses import replace
from collections.abc import Callable

from pulse.ports import Storage
from pulse.domain.poll import PulseConfig, PulseResults
from pulse.domain.guards import Clause
from pulse.domain.progress import Progress
from pulse.services.polling import run_poll
from pulse.application.blocked import stored, require
from pulse.application.validator import Validator
from pulse.application.connection import ModelConnection


class Polls:
    def __init__(self, storage: Storage, connection: ModelConnection, validate: Validator):
        self._storage = storage
        self._connection = connection
        self._validate = validate

    def names(self) -> list[str]:
        return self._storage.poll_names()

    def load(self, name: str) -> tuple[PulseConfig, list[Clause]]:
        poll = self._storage.get_poll(name)
        found, missing = self._validate.existing_tables(poll)

        return replace(poll, tables=found), missing

    def delete(self, name: str) -> None:
        stored(self._storage.delete_poll(name))

    def check_save(self, poll: PulseConfig) -> Clause | None:
        return self._validate.save(poll)

    def save(self, poll: PulseConfig) -> None:
        poll = replace(poll, name=poll.name.strip() if poll.name else poll.name)
        require(self.check_save(poll))
        stored(self._storage.save_poll(poll))

    def check_run(self, name: str | None) -> Clause | None:
        return self._validate.run(name)

    def unsaved_changes(self, name: str, draft: PulseConfig) -> Clause | None:
        return self._validate.unsaved_changes(name, draft)

    def run(self, name: str, progress: Callable[[Progress], None] | None = None, batch_size: int = 1) -> PulseResults:
        """Runs the saved poll `name` and stores its results.

        Args:
            name: The saved poll to run.
            progress: Receives each step of the run.
            batch_size: Prompts per request.

        Returns:
            The stored results.

        Raises:
            Blocked: The run guards fail.
        """
        require(self.check_run(name))

        return run_poll(
            runner=self._connection.model,
            storage=self._storage,
            poll_name=name,
            progress=progress,
            batch_size=batch_size,
        )
