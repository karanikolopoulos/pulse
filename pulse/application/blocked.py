from pulse.domain.poll import Status
from pulse.domain.guards import Clause, storage_refused


class Blocked(Exception):
    """A use case was called although its guards fail."""

    def __init__(self, clause: Clause):
        super().__init__(clause.msg)
        self.clause = clause


def require(failure: Clause | None) -> None:
    if failure is not None:
        raise Blocked(failure)


def stored(status: Status) -> None:
    # raises Blocked when storage refused the write
    require(storage_refused(status))
