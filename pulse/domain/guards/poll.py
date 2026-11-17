"""A poll that can be saved, a saved poll that can be run, and the form compared with its saved version."""

from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.poll import PulseConfig, has_placeholder
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.names import NameGuards
from pulse.domain.guards.prompts import valid_templates


@dataclass(frozen=True)
class PollGuards(Guards):
    """A poll that can be saved and run."""

    poll: PulseConfig

    @property
    def has_prompts(self) -> Clause:
        return Clause(
            ok=all((self.poll.persona, self.poll.question, self.poll.answer)),
            code="INCOMPLETE_PROMPTS",
            msg="Incomplete prompt configuration.",
        )

    @property
    def placeholder_has_personas(self) -> Clause:
        """A persona template needs a personas table to fill it."""
        return Clause(
            ok=not has_placeholder(self.poll.persona) or bool(self.poll.tables.personas),
            code="PLACEHOLDER_WITHOUT_PERSONAS",
            msg="Persona contains placeholder but no file selected.",
        )

    @property
    def personas_have_placeholder(self) -> Clause:
        """A personas table needs a persona template to fill."""
        return Clause(
            ok=not self.poll.tables.personas or has_placeholder(self.poll.persona),
            code="PERSONAS_WITHOUT_PLACEHOLDER",
            msg="Batch personas selected but no placeholder in prompt.",
        )

    @property
    def has_completions(self) -> Clause:
        return Clause(
            ok=bool(self.poll.tables.completions),
            code="NO_COMPLETIONS",
            msg="No completions selected.",
        )

    @property
    def valid_templates(self) -> Clause:
        return valid_templates(self.poll)

    def __iter__(self) -> Iterator[Clause]:
        if self.poll.name is not None:  # a new poll is named in the save dialog
            yield from NameGuards(self.poll.name)
        yield self.valid_templates
        yield self.has_prompts
        yield self.placeholder_has_personas
        yield self.personas_have_placeholder
        yield self.has_completions


@dataclass(frozen=True)
class RunGuards(Guards):
    """A saved poll that can be run."""

    poll: PulseConfig
    selected_poll: str | None

    @property
    def has_selected_poll(self) -> Clause:
        return Clause(
            ok=bool(self.selected_poll),
            code="NO_POLL_SELECTED",
            msg="No task selected.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield self.has_selected_poll
        yield from PollGuards(self.poll)


@dataclass(frozen=True)
class SavedPollGuards(Guards):
    """The poll in the form against the saved poll it edits; equality compares content, not the name."""

    draft: PulseConfig
    saved: PulseConfig

    @property
    def has_changes(self) -> Clause:
        return Clause(ok=self.draft != self.saved, code="NO_CHANGES", msg="No changes to save.")

    @property
    def in_sync(self) -> Clause:
        return Clause(
            ok=self.draft == self.saved,
            code="UNSAVED_CHANGES",
            msg="The form has unsaved changes; this run uses the saved poll.",
            severity="warning",
        )

    def __iter__(self) -> Iterator[Clause]:
        """Saving needs changes; `in_sync` is checked on its own, as a warning before a run."""
        yield self.has_changes
