### PULSE – Polling Using LLM-based Sentiment Extraction (Demo at ICDM 2025)

Available at [elidek-themis-pulse.hf.space](https://elidek-themis-pulse.hf.space)

PULSE is built with [vLLM](https://github.com/vllm-project/vllm), [lm-eval](https://github.com/EleutherAI/lm-evaluation-harness) and [Streamlit](https://github.com/streamlit/streamlit).

```bash
# install
uv sync

# serve a model (separate environment with vLLM installed)
# --max-logprobs -1 lets PULSE rank tokens over the whole vocabulary
vllm serve meta-llama/Llama-3.1-8B-Instruct --max-logprobs -1

# open PULSE at http://localhost:8501 and enter the vLLM server URL (http://localhost:8000) in the sidebar
uv run pulse
```

```bash
# development
uv run pytest
uv run ruff check
uv run lint-imports
```
