from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.guards.base import Clause, Guards

MAX_NAME_LENGTH = 100


@dataclass(frozen=True)
class NameGuards(Guards):
    """Passes when a name is safe to use as a file name."""

    name: str | None  # a poll or table name, as entered

    def __iter__(self) -> Iterator[Clause]:
        yield self.not_blank
        yield self.no_slashes
        yield self.no_leading_dot
        yield self.printable
        yield self.short

    @property
    def not_blank(self) -> Clause:
        return Clause(
            ok=bool(self.name and self.name.strip()),
            code="INVALID_NAME",
            msg="Enter a name.",
        )

    @property
    def no_slashes(self) -> Clause:
        name = self.name or ""
        return Clause(
            ok="/" not in name and "\\" not in name,
            code="INVALID_NAME",
            msg="A name can't contain slashes.",
        )

    @property
    def no_leading_dot(self) -> Clause:
        return Clause(
            ok=not (self.name or "").startswith("."),
            code="INVALID_NAME",
            msg="A name can't start with a dot.",
        )

    @property
    def printable(self) -> Clause:
        return Clause(
            ok=(self.name or "").isprintable(),
            code="INVALID_NAME",
            msg="A name can't contain control characters.",
        )

    @property
    def short(self) -> Clause:
        return Clause(
            ok=len(self.name or "") <= MAX_NAME_LENGTH,
            code="INVALID_NAME",
            msg=f"A name can be at most {MAX_NAME_LENGTH} characters.",
        )
