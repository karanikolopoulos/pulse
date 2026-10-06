"""The personas and completions tables a poll refers to."""

from dataclasses import dataclass
from collections.abc import Iterable, Iterator

from pulse.domain.poll import PulseConfig
from pulse.domain.guards.base import Clause, Guards


@dataclass(frozen=True)
class TableGuards(Guards):
    """The personas and completions tables a poll refers to exist."""

    poll: PulseConfig
    personas: Iterable[str]
    completions: Iterable[str]

    @property
    def personas_exist(self) -> Clause:
        return Clause(
            ok=not self.poll.docs or self.poll.docs in self.personas,
            code="PERSONAS_NOT_FOUND",
            msg=f"Persona file '{self.poll.docs}' not found.",
        )

    @property
    def completions_exist(self) -> Clause:
        return Clause(
            ok=self.poll.completions in self.completions,
            code="COMPLETIONS_NOT_FOUND",
            msg=f"Completions file '{self.poll.completions}' not found.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield self.personas_exist
        yield self.completions_exist
