from pulse.ports import Storage
from pulse.domain.poll import PulseResults
from pulse.domain.guards import Clause
from pulse.services.results import PollSummary
from pulse.application.blocked import stored, require
from pulse.application.validator import Validator


class Results:
    def __init__(self, storage: Storage, validate: Validator):
        self._storage = storage
        self._validate = validate

    def saved(self) -> list[PulseResults]:
        return self._storage.results()

    def delete(self, results: PulseResults) -> None:
        stored(self._storage.delete_results(task=results.task, model=results.model))

    def check_summarize(self, aliases: list[str] | None) -> Clause | None:
        return self._validate.summarize(aliases)

    def summarize(self, results: PulseResults, aliases: list[str] | None = None) -> PollSummary:
        """A saved run, summarized per persona group."""
        require(self.check_summarize(aliases))
        return PollSummary.from_results(results, aliases=aliases)
