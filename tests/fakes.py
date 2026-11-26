"""Fast stand-ins for the model server and model, so tests run without a GPU. Storage is real: a temp dir."""

import math

from pulse.ports import ChatModel, ModelServer
from pulse.domain.types import Token, Sequence
from pulse.domain.progress import Meter


class FakeModel(ChatModel):
    """Every word is one token with rank 1; every next-token distribution is (0.5, 0.3, 0.2)."""

    model = "fake"
    max_logprobs = 10
    max_logprobs_known = True
    has_chat_template = True

    def score(self, chat, continuations):
        return [Sequence(tokens=[Token(token=f" {w}", logprob=-1.0, rank=1) for w in c.split()]) for c in continuations]

    def next_tokens(self, chat, prefixes, k):
        tokens = [Token(token=str(i), logprob=math.log(p), rank=i) for i, p in enumerate((0.5, 0.3, 0.2), 1)]
        return [tokens] * len(prefixes)

    def run_poll(self, poll, personas, completions, progress=None, batch_size=1):
        self.batch_size = batch_size
        meter, rows = Meter(progress), personas or [None]
        meter.start("Polling", total=len(rows))
        meter.advance("Polling", n=len(rows))
        return [dict.fromkeys(completions["alias"], 0.5) for _ in rows]


class FakeServer(ModelServer):
    def models(self):
        return ["fake"]

    def open(self, model):
        return FakeModel()

    def alive(self):
        return True
