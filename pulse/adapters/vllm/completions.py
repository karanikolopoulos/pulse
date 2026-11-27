import json
import logging

from http import HTTPStatus
from operator import itemgetter
from functools import cached_property
from contextlib import contextmanager
from dataclasses import dataclass
from collections.abc import Generator

import requests

from lm_eval.api.instance import Instance
from lm_eval.models.api_models import JsonChatStr, TemplateAPI

from pulse.domain.types import Chat, Token
from pulse.domain.progress import Meter
from pulse.adapters.vllm.types import Prompt, ModelCard, SampleRequest

_LOGGER = logging.getLogger(__name__)

SEED = 2025
DEFAULT_MAX_LOGPROBS = 20  # vLLM's default --max-logprobs
REQUEST_LOGPROBS = 20  # top logprobs each request asks for, unless it sets its own

TOKENIZING = "Tokenizing inputs"
REQUESTING = "Requesting API"


def merge_system_message(chat: Chat) -> Chat:
    """Prepends a leading system message to the first user message, without modifying `chat`."""
    if not chat or chat[0]["role"] != "system":
        return chat

    system, *rest = chat
    if rest and rest[0]["role"] == "user":
        user, *rest = rest
        rest = [{**user, "content": f"{system['content']}\n{user['content']}"}, *rest]

    return rest


@dataclass(frozen=True)
class ServerTokenizer:
    """The served model's tokenizer and chat template, applied by the server's /tokenize."""

    url: str  # the server's /tokenize
    model: str  # the served name
    headers: dict[str, str]

    def encode(self, text: str) -> list[int]:
        return self._tokenize(prompt=text, add_special_tokens=False)

    def encode_chat(self, chat: Chat) -> list[int]:
        continued = chat[-1]["role"] == "assistant"

        return self._tokenize(
            messages=chat,
            add_generation_prompt=not continued,
            continue_final_message=continued,
            add_special_tokens=False,
        )

    def accepts(self, chat: Chat) -> bool:
        """Whether the server can apply its chat template to `chat`.

        Raises:
            ConnectionError: /tokenize can't be reached or answers with an error other than a rejection.
        """
        try:
            resp = self._post(messages=chat, add_generation_prompt=True)
            if resp.status_code == HTTPStatus.BAD_REQUEST:
                return False
            resp.raise_for_status()
        except requests.RequestException as error:
            raise ConnectionError(f"The server's /tokenize is unavailable: {error}") from error

        return True

    def _tokenize(self, **body) -> list[int]:
        resp = self._post(**body)
        resp.raise_for_status()
        return resp.json()["tokens"]

    def _post(self, **body) -> requests.Response:
        return requests.post(self.url, json={"model": self.model, **body}, headers=self.headers, timeout=30)


class VLLMCompletions(TemplateAPI):
    """lm-eval's API model on a vLLM server's /v1/completions, with inputs tokenized by the server."""

    tokenizer: ServerTokenizer

    def __init__(
        self,
        base_url: str,
        tokenize_url: str,
        api_key: str | None,
        model_card: ModelCard,
        **kwargs,
    ):
        self.model_card = model_card

        super().__init__(
            base_url=base_url,  # /v1/completions
            model=model_card.id,
            tokenizer_backend="none",
            **kwargs,
        )

        self.api_key = api_key
        self.tokenizer = ServerTokenizer(url=tokenize_url, model=model_card.id, headers=self.header)
        self.tokenized_requests = True
        self.meter = Meter()  # a poll's, while `run_poll` runs it

    @property
    def model_id(self) -> str:
        return self.model_card.id

    @contextmanager
    def running(self, meter: Meter, batch_size: int) -> Generator[None]:
        """Reports to `meter` and sends `batch_size` prompts per request, until the block exits."""
        self.meter, self._batch_size = meter, batch_size
        try:
            yield
        finally:
            self.meter, self._batch_size = Meter(), 1

    def sample(self, requests: list[SampleRequest], **kwargs) -> list[Prompt]:
        # each chat and continuation as token ids, keyed by None: not cached
        pairs = [(self.apply_chat_template(chat), text) for chat, text in (req.args for req in requests)]
        sample_requests = [(None, context, continuation) for context, continuation in self.encode_pairs(pairs)]

        # one prompt per request, each chat followed by its continuation, and where the continuation starts
        inputs, ctxlens, _ = self.batch_loglikelihood_requests([sample_requests])
        outputs = self.model_call(messages=inputs, generate=False, **kwargs)  # a single request for all prompts
        # each prompt's choice, split at its context length
        parsed = self.parse_logprobs(
            outputs=outputs,
            tokens=inputs,
            ctxlens=ctxlens,
            **kwargs,
        )

        return parsed

    def loglikelihood(self, requests: list[Instance], disable_tqdm: bool = False) -> list[tuple[float, bool]]:
        """lm-eval's, with each chat and continuation tokenized by the server."""
        pairs = [req.args for req in requests]  # (chat, continuation) per request
        encoded = self.encode_pairs(pairs)
        self.meter.start(REQUESTING, total=len(requests))

        # lm-eval batches the requests and keys its cache by each (chat, continuation)
        return self._loglikelihood_tokens(
            [
                (
                    pair,
                    context,
                    continuation,
                )
                for pair, (context, continuation) in zip(
                    pairs,
                    encoded,
                    strict=True,
                )
            ],
            disable_tqdm=disable_tqdm,
        )

    def encode_pairs(self, pairs: list[tuple[JsonChatStr, str]]) -> list[tuple[list[int], list[int]]]:
        """Each (chat, continuation) as token ids, asking the server once per distinct chat and continuation."""
        # personas repeat continuations and completions repeat chats, so each is tokenized once
        chats, texts = {chat for chat, _ in pairs}, {text for _, text in pairs}
        self.meter.start(TOKENIZING, total=len(chats) + len(texts))
        chat_ids, text_ids = {}, {}

        # the chat with the template applied, the continuation as plain text
        for chat in chats:
            chat_ids[chat] = self.tokenizer.encode_chat(json.loads(chat.prompt))
            self.meter.advance(TOKENIZING)

        for text in texts:
            text_ids[text] = self.tokenizer.encode(text)
            self.meter.advance(TOKENIZING)

        return [(chat_ids[chat], text_ids[text]) for chat, text in pairs]

    def model_call(
        self,
        messages: list[list[int]] | list[str] | list[JsonChatStr],
        *,
        generate: bool = True,
        gen_kwargs: dict | None = None,
        **kwargs,
    ) -> dict | None:
        outputs = super().model_call(messages, generate=generate, gen_kwargs=gen_kwargs, **kwargs)
        self.meter.advance(REQUESTING, n=len(messages))

        return outputs

    def _create_payload(
        self,
        messages: list[list[int]] | list[dict] | list[str] | str,
        generate=False,
        gen_kwargs: dict | None = None,
        seed: int = SEED,
        eos=None,
        **kwargs,
    ) -> dict:
        if generate:
            raise NotImplementedError

        extra_body = kwargs.pop("extra_body", {})

        to_ret = {
            "model": self.model_id,
            "prompt": messages,
            "temperature": 1,
            "max_tokens": 1,
            "logprobs": REQUEST_LOGPROBS,
            "seed": seed,
            "echo": True,
            "prompt_logprobs": 1,
            **extra_body,  # overrides the defaults above
        }

        _LOGGER.debug("payload: %s", to_ret)
        return to_ret

    @staticmethod
    def parse_logprobs(
        outputs: dict | list[dict],
        tokens: list[list[int]] = None,
        ctxlens: list[int] = None,
        **kwargs,
    ) -> list[list[Token]]:
        results = []
        if not isinstance(outputs, list):
            outputs = [outputs]

        for out in outputs:
            choice_ctxlen = zip(sorted(out["choices"], key=itemgetter("index")), ctxlens)
            for choice, ctxlen in choice_ctxlen:
                results.append(Prompt(choice=choice, ctxlen=ctxlen))

        return results

    @staticmethod
    def parse_generations(outputs: dict | list[dict], **kwargs) -> Prompt:
        raise NotImplementedError

    def apply_chat_template(self, chat_history, add_generation_prompt=True) -> JsonChatStr:
        if not self.supports_system_role:
            chat_history = merge_system_message(chat_history)

        return JsonChatStr(json.dumps(chat_history, ensure_ascii=False))

    @cached_property
    def has_chat_template(self) -> bool:
        accepted = self.tokenizer.accepts([{"role": "user", "content": "user"}])

        if not accepted:
            _LOGGER.warning("%s has no chat template", self.model)

        return accepted

    @cached_property
    def supports_system_role(self) -> bool:
        probe = [{"role": "system", "content": "system"}, {"role": "user", "content": "user"}]

        if not self.tokenizer.accepts(probe):
            _LOGGER.info("%s has no system role, merging it into the user message", self.model)
            return False

        return True
