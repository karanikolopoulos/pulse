import re
import logging

from http import HTTPStatus
from typing import Any, Self
from functools import cached_property
from dataclasses import field, dataclass
from collections.abc import Callable

import requests

from pulse.ports import ChatModel, ModelServer
from pulse.domain.poll import PulseConfig
from pulse.domain.types import Chat, Token, Sequence
from pulse.domain.progress import Progress
from pulse.adapters.vllm.types import Prompt, ModelCard, SampleRequest
from pulse.adapters.vllm.polling import run_poll
from pulse.adapters.vllm.completions import SEED, DEFAULT_MAX_LOGPROBS, VLLMCompletions

_LOGGER = logging.getLogger(__name__)

_PROBE_LOGPROBS = 10_000_000  # vLLM rejects and repots its limit
_MAX_ALLOWED = re.compile(r"max allowed: (\d+)")


@dataclass(frozen=True)
class VLLMModel(ChatModel):
    """`LanguageModel` backed by a vLLM server's /v1/completions endpoint."""

    base_url: str
    model_card: ModelCard
    token: str | None = field(default=None, compare=False, hash=False)
    max_logprobs: int = DEFAULT_MAX_LOGPROBS
    seed: int = SEED
    max_logprobs_known: bool = field(default=True, compare=False)  # False: read failed, using the default

    @cached_property
    def model(self) -> str:
        return self.model_card.root

    @cached_property
    def completions_endpoint(self) -> str:
        return f"{self.base_url}/v1/completions"

    @cached_property
    def tokenize_endpoint(self) -> str:
        return f"{self.base_url}/tokenize"

    @cached_property
    def lm(self) -> VLLMCompletions:
        """The lm-eval model that sends the requests."""
        return VLLMCompletions(
            base_url=self.completions_endpoint,
            tokenize_url=self.tokenize_endpoint,
            api_key=self.token or "EMPTY",
            model_card=self.model_card,
            seed=self.seed,
        )

    @property
    def has_chat_template(self) -> bool:
        return self.lm.has_chat_template

    def score(self, chat: Chat, continuations: list[str]) -> list[Sequence]:
        prompts = self._sample(chat=chat, continuations=continuations, logprobs=1)
        return [prompt.continuation for prompt in prompts]

    def next_tokens(self, chat: Chat, prefixes: list[str], k: int) -> list[list[Token]]:
        prompts = self._sample(chat=chat, continuations=prefixes, logprobs=k)
        return [prompt.next_tokens for prompt in prompts]

    def run_poll(
        self,
        poll: PulseConfig,
        personas: list[dict[str, Any]] | None,
        completions: dict[str, list[str]],
        progress: Callable[[Progress], None] | None = None,
        batch_size: int = 1,
    ) -> list[dict[str, float]]:
        return run_poll(
            lm=self.lm,
            poll=poll,
            personas=personas,
            completions=completions,
            progress=progress,
            batch_size=batch_size,
        )

    def _sample(self, chat: Chat, continuations: list[str], logprobs: int) -> list[Prompt]:
        requests = [SampleRequest(context=chat, continuation=continuation) for continuation in continuations]
        return self.lm.sample(requests=requests, extra_body={"logprobs": logprobs, "echo": False})


@dataclass(frozen=True)
class VLLMConnection(ModelServer):
    """A vLLM server at `base_url`."""

    base_url: str
    token: str | None = None
    seed: int = SEED

    @property
    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def get_models(self) -> tuple[ModelCard]:
        """The server's model cards.

        Raises:
            ConnectionError: The server doesn't list its models, e.g. with a wrong API key.
        """
        try:
            resp = requests.get(f"{self.base_url}/v1/models", headers=self.headers, timeout=10)
            resp.raise_for_status()
            data = resp.json().get("data", [])
        except (requests.RequestException, ValueError, AttributeError) as error:
            raise ConnectionError(f"Could not list the models at {self.base_url}: {error}") from error

        return tuple(ModelCard.from_dict(m) for m in data)

    def models(self) -> list[str]:
        return [card.root for card in self.get_models()]

    def alive(self) -> bool:
        try:
            return requests.get(f"{self.base_url}/health", timeout=2).status_code == HTTPStatus.OK
        except requests.RequestException:
            return False

    def open(self, model: str) -> VLLMModel:
        """The served model loaded from `model` (its `root`), with the server's max_logprobs."""
        card = next(card for card in self.get_models() if card.root == model)
        max_logprobs = self.resolve_max_logprobs(model_card=card)
        opened = VLLMModel(
            base_url=self.base_url,
            token=self.token,
            model_card=card,
            max_logprobs=max_logprobs or DEFAULT_MAX_LOGPROBS,
            seed=self.seed,
            max_logprobs_known=max_logprobs is not None,
        )
        _LOGGER.info(
            "Opened %s, served as %s, max_logprobs %s, chat template %s",
            card.root,
            card.id,
            opened.max_logprobs,
            opened.has_chat_template,
        )

        return opened

    def resolve_max_logprobs(self, model_card: ModelCard) -> int | None:
        """Reads the server's --max-logprobs from its error on an over-limit request."""
        payload = {**model_card.payload, "prompt": " ", "max_tokens": 1, "logprobs": _PROBE_LOGPROBS}

        try:
            resp = requests.post(
                f"{self.base_url}/v1/completions",
                json=payload,
                headers=self.headers,
                timeout=10,
            )
            error = resp.json().get("error")  # vLLM rejects it, stating its limit
        except (requests.RequestException, ValueError, AttributeError):  # unreachable, or not JSON
            error = None

        # None unless the error is vLLM's logprobs rejection
        max_logprobs = parse_max_logprobs(error)
        if max_logprobs is None:
            _LOGGER.warning("Could not read max_logprobs for %s", model_card.id)

        return max_logprobs

    @classmethod
    def connect(cls, url: str, token: str | None = None) -> Self:
        """A connection to the running server at `url`.

        Raises:
            ConnectionError: /health doesn't answer OK, with the reason.
        """
        base_url = normalize_url(url)
        try:
            resp = requests.get(f"{base_url}/health", timeout=5)
        except (requests.exceptions.InvalidURL, requests.exceptions.MissingSchema, requests.exceptions.InvalidSchema):
            raise ConnectionError(f"Invalid URL: {url}.") from None
        except requests.exceptions.Timeout:
            raise ConnectionError(f"{base_url} did not answer in time.") from None
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"No server is answering at {base_url}.") from None
        except requests.RequestException as error:
            raise ConnectionError(f"Could not reach {base_url}: {error}") from None

        if resp.status_code != HTTPStatus.OK:
            raise ConnectionError(f"{base_url} answered {resp.status_code}: is it a vLLM server?")

        return cls(base_url=base_url, token=token)


def parse_max_logprobs(error: Any) -> int | None:
    """The limit in vLLM's rejection of an over-limit `logprobs` (a 400 on that parameter), else None."""
    if not isinstance(error, dict) or error.get("param") != "logprobs" or error.get("code") != HTTPStatus.BAD_REQUEST:
        return None
    match = _MAX_ALLOWED.search(str(error.get("message", "")))

    return int(match.group(1)) if match else None


def normalize_url(url: str) -> str:
    """The server's base URL: "localhost:8000", "http://localhost:8000/" and ".../v1" all give "http://localhost:8000"."""
    url = url.strip().rstrip("/").removesuffix("/v1")
    return url if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url) else f"http://{url}"
