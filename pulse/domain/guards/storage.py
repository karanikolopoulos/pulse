from pulse.domain.poll import Status
from pulse.domain.guards.base import Clause


def storage_refused(status: Status) -> Clause | None:
    if status is Status.OK:
        return None

    return Clause(ok=False, code="STORAGE_REFUSED", msg=status.value)
