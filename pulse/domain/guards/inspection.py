from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.poll import PulseConfig
from pulse.domain.templates import has_placeholder
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.poll import PollGuards
from pulse.domain.guards.tables import TableGuards, StoredTables
from pulse.domain.guards.connection import ConnectionState, ConnectionGuards


@dataclass(frozen=True)
class ExploreGuards(Guards):
    """Passes when the next-token explorer can send the prompt as is."""

    connection: ConnectionState  # the session's model server
    poll: PulseConfig  # the inspected poll, with its persona filled in or left out

    def __iter__(self) -> Iterator[Clause]:
        yield from ConnectionGuards(self.connection)
        yield self.valid_templates
        yield self.has_question_and_answer
        yield self.no_template

    @property
    def has_question_and_answer(self) -> Clause:
        return Clause(
            ok=bool(self.poll.question and self.poll.answer),
            code="INCOMPLETE_PROMPTS",
            msg="Enter a question and an answer.",
        )

    @property
    def no_template(self) -> Clause:
        prompts = (self.poll.persona, self.poll.question, self.poll.answer)
        return Clause(
            ok=not any(map(has_placeholder, prompts)),
            code="PROMPT_TEMPLATE",
            msg="The prompt contains a template placeholder. Inspect one concrete persona.",
        )

    @property
    def valid_templates(self) -> Clause:
        return PollGuards(self.poll).valid_templates


@dataclass(frozen=True)
class RankingGuards(Guards):
    """Passes when a poll's completions can be ranked.

    No personas table is needed: the persona is filled in by hand, or left out for the baseline.
    """

    connection: ConnectionState  # the session's model server
    poll: PulseConfig  # the inspected poll, with its persona filled in or left out
    stored: StoredTables  # the tables in storage

    def __iter__(self) -> Iterator[Clause]:
        yield from ExploreGuards(self.connection, self.poll)
        yield PollGuards(self.poll).has_completions
        yield TableGuards(self.poll, self.stored).completions_exist
