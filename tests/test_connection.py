import pytest

from pulse.adapters.vllm.client import normalize_url


@pytest.mark.parametrize(
    "url", ["http://localhost:8000", "http://localhost:8000/", "http://localhost:8000/v1", "localhost:8000/v1/"]
)
def test_urls_name_the_same_server(url):
    assert normalize_url(url) == "http://localhost:8000"
