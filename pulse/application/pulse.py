from collections.abc import Callable

from pulse.ports import Storage, ModelServer
from pulse.application.polls import Polls
from pulse.application.tables import Tables
from pulse.application.results import Results
from pulse.application.validator import Validator
from pulse.application.connection import ModelConnection
from pulse.application.inspection import Inspection


class Pulse:
    """Facade over one session's use cases, grouped by what they act on."""

    def __init__(self, storage: Storage, connect: Callable[[str, str | None], ModelServer]):
        self.connection = ModelConnection(connect)
        validate = Validator(storage, self.connection)
        self.polls = Polls(storage, self.connection, validate)
        self.tables = Tables(storage, validate)
        self.results = Results(storage, validate)
        self.inspection = Inspection(storage, self.connection, validate)
