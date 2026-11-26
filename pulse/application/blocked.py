from pulse.domain.poll import Status
from pulse.domain.guards import Clause


class Blocked(Exception):
    """A use case was called although its guards fail."""

    def __init__(self, clause: Clause):
        super().__init__(clause.msg)
        self.clause = clause


def require(failure: Clause | None) -> None:
    if failure is not None:
        raise Blocked(failure)


def stored(status: Status) -> None:
    """Storage refused a write the guards allowed, e.g. a poll with another poll's content."""
    if status != Status.OK:
        raise Blocked(
            Clause(
                ok=False,
                code="STORAGE_REFUSED",
                msg=status.value,
            )
        )
