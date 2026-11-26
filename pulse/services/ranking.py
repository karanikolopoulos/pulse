"""Completion analysis: how each completion token ranks against the model's elbow at that position."""

import time

from typing import Self
from functools import cached_property
from dataclasses import dataclass
from collections.abc import Iterator

import pandas as pd

from pulse.ports import LanguageModel
from pulse.domain.poll import PulseConfig
from pulse.domain.types import Chat, Sequence
from pulse.domain.scoring import elbow_rank, within_elbow, token_prefixes
from pulse.domain.progress import Progress

V_PCT = 0.2  # share of max_logprobs sampled at each position
MIN_P = 0.99  # cumulative probability that defines the elbow


@dataclass
class Ranker:
    """Ranks each completion's tokens against the model's elbow, step by step; each step is a cached property,
    so ranking the same inputs again calls no model."""

    model: LanguageModel
    chat: Chat
    group_a: list[str]
    group_b: list[str]

    v_pct: float = V_PCT
    min_p: float = MIN_P

    @classmethod
    def from_poll(
        cls,
        model: LanguageModel,
        poll: PulseConfig,
        completions: pd.DataFrame,
        reuse: Self | None = None,
    ) -> Self:
        """A ranker for the poll's chat and completions table, or `reuse` if its inputs are the same.

        `reuse` keeps its computed steps, so ranking the same inputs again calls no model.
        """
        ranker = cls(
            model=model,
            chat=poll.chat,
            group_a=completions["A"].tolist(),
            group_b=completions["B"].tolist(),
        )
        if reuse is not None and reuse == ranker:
            return reuse
        return ranker

    @property
    def completions(self) -> list[str]:
        return self.group_a + self.group_b

    @cached_property
    def sequences(self) -> list[Sequence]:
        """Each completion's tokens with their logprob and rank."""
        return self.model.score(chat=self.chat, continuations=[f" {c}" for c in self.completions])

    @cached_property
    def elbows(self) -> list[list[int]]:
        """Elbow rank at every token position of each completion."""
        prefixes = [token_prefixes(sequence.tokens) for sequence in self.sequences]
        unique = list(dict.fromkeys(p for completion_prefixes in prefixes for p in completion_prefixes))

        k = int(self.model.max_logprobs * self.v_pct)
        distributions = self.model.next_tokens(chat=self.chat, prefixes=unique, k=k)
        elbow_at = {
            prefix: elbow_rank(logprobs=[t.logprob for t in tokens], min_p=self.min_p)
            for prefix, tokens in zip(unique, distributions)
        }

        return [[elbow_at[p] for p in completion_prefixes] for completion_prefixes in prefixes]

    @cached_property
    def rankings(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Metrics, ranks, elbows and which tokens rank inside them, per completion, for group A and group B."""
        df = pd.DataFrame(
            [sequence.data for sequence in self.sequences],
            index=pd.Index(self.completions, name="completion"),
        ).drop(columns="text")
        df["elbows"] = self.elbows
        df["in_elbow"] = [within_elbow(ranks, elbows) for ranks, elbows in zip(df["ranks"], df["elbows"])]

        n_a = len(self.group_a)
        return df.iloc[:n_a], df.iloc[n_a:]

    def steps(self) -> Iterator[Progress]:
        """Computes the rankings, yielding before each step and once when done; a step computed before is instant."""
        steps = (
            ("Scoring completions", lambda: self.sequences),
            ("Calculating elbows", lambda: self.elbows),
            ("Gathering metrics", lambda: self.rankings),
        )
        start = time.perf_counter()
        for done, (stage, compute) in enumerate(steps):
            yield Progress(stage=stage, done=done, total=len(steps), elapsed=time.perf_counter() - start)
            compute()
        yield Progress(
            stage="Rankings complete", done=len(steps), total=len(steps), elapsed=time.perf_counter() - start
        )
