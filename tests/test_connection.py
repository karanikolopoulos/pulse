import pytest
import requests

from pulse.adapters.vllm import client
from pulse.adapters.vllm.types import ModelCard
from pulse.adapters.vllm.client import VLLMConnection, normalize_url, parse_max_logprobs

# vLLM 0.34's answer to the max_logprobs probe, with --max-logprobs 1024
VLLM_REJECTION = {
    "message": "Requested sample logprobs of 10000000, which is greater than max allowed: 1024 "
    "(parameter=logprobs, value=10000000)",
    "type": "BadRequestError",
    "param": "logprobs",
    "code": 400,
}


@pytest.mark.parametrize(
    "url", ["http://localhost:8000", "http://localhost:8000/", "http://localhost:8000/v1", "localhost:8000/v1/"]
)
def test_urls_name_the_same_server(url):
    assert normalize_url(url) == "http://localhost:8000"


def test_reads_the_limit_from_vllms_rejection():
    assert parse_max_logprobs(VLLM_REJECTION) == 1024


@pytest.mark.parametrize(
    "error",
    [
        {**VLLM_REJECTION, "param": "max_tokens"},
        {**VLLM_REJECTION, "message": "logprobs must be at most 1024"},
        {"message": "Not Found", "code": 404},
        None,
    ],
)
def test_anything_else_is_no_limit(error):
    assert parse_max_logprobs(error) is None


def test_an_unreachable_server_has_no_limit(monkeypatch):
    def refuse(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(client.requests, "post", refuse)
    server = VLLMConnection(base_url="http://localhost:1")
    assert server.resolve_max_logprobs(ModelCard(id="m", root="m")) is None
