from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.guards.base import Clause, Guards


@dataclass(frozen=True)
class SummaryGuards(Guards):
    """Passes when a saved run can be summarized."""

    aliases: list[str] | None  # the completions to summarize, or None for all of them

    def __iter__(self) -> Iterator[Clause]:
        yield self.has_completions

    @property
    def has_completions(self) -> Clause:
        return Clause(
            ok=self.aliases is None or len(self.aliases) > 0,
            code="NO_COMPLETIONS_SELECTED",
            msg="Select at least one completion.",
        )
