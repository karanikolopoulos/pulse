from typing import Any, Protocol
from collections.abc import Callable

import pandas as pd

from pulse.domain.poll import Status, PulseConfig, PulseResults
from pulse.domain.types import Chat, Token, Sequence
from pulse.domain.tables import TableKind
from pulse.domain.progress import Progress


class LanguageModel(Protocol):
    """A chat model that exposes token-level log-probabilities."""

    @property
    def max_logprobs(self) -> int: ...

    @property
    def has_chat_template(self) -> bool: ...

    @property
    def max_logprobs_known(self) -> bool: ...

    def score(self, chat: Chat, continuations: list[str]) -> list[Sequence]:
        """Logprob and rank of every token of each continuation, appended verbatim to the chat."""
        ...

    def next_tokens(self, chat: Chat, prefixes: list[str], k: int) -> list[list[Token]]:
        """Top-k next tokens after the chat followed by each prefix."""
        ...


class PollRunner(Protocol):
    """Runs a whole poll: every persona, every A/B completion pair."""

    @property
    def model(self) -> str: ...

    def run_poll(
        self,
        poll: PulseConfig,
        personas: list[dict[str, Any]] | None,
        completions: dict[str, list[str]],
        progress: Callable[[Progress], None] | None = None,
        batch_size: int = 1,
    ) -> list[dict[str, float]]:
        """Scores a poll on every persona.

        Args:
            poll: The poll to run.
            personas: One row per persona, or None to run the poll once without a persona.
            completions: The completions to score, by alias.
            progress: Receives each step of the run.
            batch_size: Prompts per request. Above 1, the scores may depend on the batch.

        Returns:
            P(A) - P(B) per completion alias, one dict per persona.
        """
        ...


class ChatModel(LanguageModel, PollRunner, Protocol):
    """A model that can be explored, ranked and polled."""


class ModelServer(Protocol):
    """A server hosting chat models, e.g. one vLLM instance or a router in front of several."""

    def models(self) -> list[str]: ...

    def open(self, model: str) -> ChatModel: ...

    def alive(self) -> bool: ...


class Storage(Protocol):
    """Polls, their personas and completions tables, and poll results."""

    def poll_names(self) -> list[str]: ...

    def get_poll(self, name: str) -> PulseConfig: ...

    def save_poll(self, poll: PulseConfig) -> Status: ...

    def delete_poll(self, name: str) -> Status: ...

    def table_names(self, kind: TableKind) -> list[str]: ...

    def get_table(self, kind: TableKind, name: str) -> pd.DataFrame: ...

    def add_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status: ...

    def update_table(self, kind: TableKind, name: str, df: pd.DataFrame) -> Status: ...

    def delete_table(self, kind: TableKind, name: str) -> Status: ...

    def results(self) -> list[PulseResults]: ...

    def save_results(self, results: PulseResults) -> None: ...

    def delete_results(self, task: str, model: str) -> Status: ...
