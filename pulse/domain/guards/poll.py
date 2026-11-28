from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.poll import PulseConfig
from pulse.domain.templates import template_error, has_placeholder
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.names import NameGuards
from pulse.domain.guards.tables import TableGuards, StoredTables
from pulse.domain.guards.connection import ConnectionState, ConnectionGuards


@dataclass(frozen=True)
class PollGuards(Guards):
    """Passes when a poll is complete, so it can be saved and run."""

    poll: PulseConfig  # a poll from the form or from storage

    def __iter__(self) -> Iterator[Clause]:
        if self.poll.name is not None:  # a new poll is named in the save dialog
            yield from NameGuards(self.poll.name)
        yield self.valid_templates
        yield self.has_prompts
        yield self.placeholder_has_personas
        yield self.personas_have_placeholder
        yield self.has_completions

    @property
    def has_prompts(self) -> Clause:
        return Clause(
            ok=all((self.poll.persona, self.poll.question, self.poll.answer)),
            code="INCOMPLETE_PROMPTS",
            msg="Incomplete prompt configuration.",
        )

    @property
    def placeholder_has_personas(self) -> Clause:
        return Clause(
            ok=not has_placeholder(self.poll.persona) or bool(self.poll.tables.personas),
            code="PLACEHOLDER_WITHOUT_PERSONAS",
            msg="Persona contains placeholder but no file selected.",
        )

    @property
    def personas_have_placeholder(self) -> Clause:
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
        errors = [
            f"Invalid {name} template: {error.rstrip('.')}."
            for name in ("persona", "question", "answer")
            if (error := template_error(getattr(self.poll, name)))
        ]
        return Clause(
            ok=not errors,
            code="INVALID_TEMPLATE",
            msg=" ".join(errors),
        )


@dataclass(frozen=True)
class SaveGuards(Guards):
    """Passes when a poll can be saved."""

    poll: PulseConfig  # the poll to save
    saved: PulseConfig | None  # the saved poll with the same name, or None

    def __iter__(self) -> Iterator[Clause]:
        yield from PollGuards(self.poll)
        yield self.has_changes

    @property
    def has_changes(self) -> Clause:
        return Clause(
            ok=self.saved is None or self.poll != self.saved,
            code="NO_CHANGES",
            msg="No changes to save.",
        )


@dataclass(frozen=True)
class RunGuards(Guards):
    """Passes when a saved poll can be run."""

    connection: ConnectionState  # the session's model server
    poll: PulseConfig | None  # the selected saved poll, or None if none is selected
    stored: StoredTables  # the tables in storage

    def __iter__(self) -> Iterator[Clause]:
        yield from ConnectionGuards(self.connection)
        yield self.has_selected_poll
        if self.poll is not None:
            yield from PollGuards(self.poll)
            yield from TableGuards(self.poll, self.stored)

    @property
    def has_selected_poll(self) -> Clause:
        return Clause(
            ok=self.poll is not None,
            code="NO_POLL_SELECTED",
            msg="No task selected.",
        )


@dataclass(frozen=True)
class UnsavedChangesGuards(Guards):
    """Passes when the form matches the saved poll a run uses."""

    draft: PulseConfig  # the poll in the form
    saved: PulseConfig | None  # the saved poll with the draft's name, or None

    def __iter__(self) -> Iterator[Clause]:
        yield self.in_sync

    @property
    def in_sync(self) -> Clause:
        return Clause(
            ok=self.saved is None or self.draft == self.saved,
            code="UNSAVED_CHANGES",
            msg="The form has unsaved changes. This run uses the saved poll.",
            severity="warning",
        )
