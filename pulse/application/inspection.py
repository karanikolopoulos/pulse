import pandas as pd

from pulse.ports import Storage
from pulse.domain.poll import PulseConfig
from pulse.domain.guards import Clause
from pulse.services.ranking import Ranker
from pulse.services.explorer import next_token_table
from pulse.application.blocked import require
from pulse.application.validator import Validator
from pulse.application.connection import ModelConnection


class Inspection:
    def __init__(self, storage: Storage, connection: ModelConnection, validate: Validator):
        self._storage = storage
        self._connection = connection
        self._validate = validate
        self._ranker: Ranker | None = None  # the last ranker, reused while its inputs don't change

    # completion analysis of one persona
    def check_ranking(self, poll: PulseConfig) -> Clause | None:
        return self._validate.rank(poll)

    def ranker(self, poll: PulseConfig) -> Ranker:
        require(self.check_ranking(poll))

        completions = self._storage.get_table(
            kind="completions",
            name=poll.tables.completions,
        )

        self._ranker = Ranker.from_poll(
            model=self._connection.model,
            poll=poll,
            completions=completions,
            reuse=self._ranker,
        )

        return self._ranker

    # next-token explorer
    def check_explore(self, poll: PulseConfig) -> Clause | None:
        return self._validate.explore(poll)

    def next_tokens(self, poll: PulseConfig, prefix: str, k: int) -> pd.DataFrame:
        require(self.check_explore(poll))
        return next_token_table(model=self._connection.model, chat=poll.chat, prefix=prefix, k=k)
