import json

import pytest
import requests

from lm_eval.models.api_models import JsonChatStr

from pulse.adapters.vllm import completions
from pulse.adapters.vllm.types import ModelCard
from pulse.adapters.vllm.completions import ServerTokenizer, VLLMCompletions

CHAT = [{"role": "user", "content": "Who?"}, {"role": "assistant", "content": "I will vote for"}]
TOKENIZER = ServerTokenizer(url="http://server/tokenize", model="m", headers={})


def respond(status: int, body: dict) -> requests.Response:
    resp = requests.Response()
    resp.status_code, resp._content = status, json.dumps(body).encode()
    return resp


@pytest.fixture
def posted(monkeypatch) -> list[dict]:
    """The bodies sent to a fake /tokenize, which gives a token per message of a chat and per character of a text."""
    bodies = []

    def post(url, **kwargs):
        body = kwargs["json"]
        bodies.append(body)
        tokens = list(range(len(body["messages"]))) if "messages" in body else [ord(c) for c in body["prompt"]]
        return respond(200, {"tokens": tokens})

    monkeypatch.setattr(completions.requests, "post", post)
    return bodies


@pytest.mark.parametrize(("chat", "continued"), [(CHAT, True), (CHAT[:1], False)])
def test_only_a_final_assistant_message_is_continued(posted, chat, continued):
    TOKENIZER.encode_chat(chat)
    assert posted[0]["continue_final_message"] is continued
    assert posted[0]["add_generation_prompt"] is not continued


def test_each_distinct_chat_and_continuation_is_tokenized_once(posted):
    lm = VLLMCompletions(
        base_url="http://server/v1/completions",
        tokenize_url="http://server/tokenize",
        api_key="EMPTY",
        model_card=ModelCard(id="m", root="m"),
    )
    chat = JsonChatStr(json.dumps(CHAT))

    encoded = lm.encode_pairs([(chat, " A"), (chat, " B"), (chat, " A")])

    assert encoded == [([0, 1], [32, 65]), ([0, 1], [32, 66]), ([0, 1], [32, 65])]
    assert len(posted) == 3  # the chat, " A" and " B"


@pytest.mark.parametrize(("status", "accepted"), [(200, True), (400, False)])
def test_a_chat_the_template_rejects_is_not_accepted(monkeypatch, status, accepted):
    monkeypatch.setattr(completions.requests, "post", lambda *args, **kwargs: respond(status, {}))
    assert TOKENIZER.accepts(CHAT) is accepted


def test_other_failures_are_errors_not_rejections(monkeypatch):
    monkeypatch.setattr(completions.requests, "post", lambda *args, **kwargs: respond(401, {}))
    with pytest.raises(requests.HTTPError):
        TOKENIZER.accepts(CHAT)
