"""A saved run that can be summarized."""

from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.guards.base import Clause, Guards


@dataclass(frozen=True)
class SummaryGuards(Guards):
    aliases: list[str] | None  # None: every completion

    @property
    def has_completions(self) -> Clause:
        return Clause(
            ok=self.aliases is None or len(self.aliases) > 0,
            code="NO_COMPLETIONS_SELECTED",
            msg="Select at least one completion.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield self.has_completions
