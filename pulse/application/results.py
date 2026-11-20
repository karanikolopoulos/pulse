from pulse.ports import Storage
from pulse.domain.poll import PulseResults
from pulse.domain.guards import Clause
from pulse.services.results import PollSummary
from pulse.application.blocked import require
from pulse.application.validator import Validator


class Results:
    def __init__(self, storage: Storage, validate: Validator):
        self._storage = storage
        self._validate = validate

    def saved(self) -> list[PulseResults]:
        return self._storage.results()

    def check_summarize(self, aliases: list[str] | None) -> Clause | None:
        return self._validate.summarize(aliases)

    def summarize(self, task: str, model: str, aliases: list[str] | None = None) -> PollSummary:
        """The saved run of `task` with `model`, summarized per persona group."""
        require(self.check_summarize(aliases))
        results = next(r for r in self.saved() if r.task == task and r.model == model)
        return PollSummary.from_results(results, aliases=aliases)
