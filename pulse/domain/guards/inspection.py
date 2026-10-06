"""Prompts the inspectors can send as is: the next-token explorer, and ranking built on it."""

from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.poll import PulseConfig, has_placeholder
from pulse.domain.guards.base import Clause, Guards
from pulse.domain.guards.poll import PollGuards
from pulse.domain.guards.prompts import valid_templates


@dataclass(frozen=True)
class ExploreGuards(Guards):
    """A prompt the next-token explorer can send as is: concrete text, the persona optional."""

    poll: PulseConfig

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
            msg="The prompt contains a template placeholder; inspect one concrete persona.",
        )

    @property
    def valid_templates(self) -> Clause:
        return valid_templates(self.poll)

    def __iter__(self) -> Iterator[Clause]:
        yield self.valid_templates
        yield self.has_question_and_answer
        yield self.no_template


@dataclass(frozen=True)
class RankingGuards(Guards):
    """A poll whose completions can be ranked: an explorable prompt and a completions table.

    Without a persona, the ranking is the no-persona baseline.
    """

    poll: PulseConfig

    def __iter__(self) -> Iterator[Clause]:
        yield from ExploreGuards(self.poll)
        yield PollGuards(self.poll).has_completions
