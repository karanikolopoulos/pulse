### PULSE – Polling Using LLM-based Sentiment Extraction (Demo at ICDM 2025)

Available at [elidek-themis-pulse.hf.space](https://elidek-themis-pulse.hf.space)

PULSE is a platform for simulating public polling using large language models.  
It uses LLMs as aggregators of public knowledge and sentiment to forecast public opinion across domains such as elections and policy debates.

Built with [vLLM](https://github.com/vllm-project/vllm), [lm-eval](https://github.com/EleutherAI/lm-evaluation-harness) and [Streamlit](https://github.com/streamlit/streamlit).

<p align="center">
  <img src="assets/referendum.png" alt="PULSE">
</p>

#### Usage

Install:

```bash
uv sync
```

Serve a model, in a separate environment with vLLM installed. `--max-logprobs -1` lets PULSE rank tokens over the whole vocabulary:

```bash
vllm serve meta-llama/Llama-3.1-8B-Instruct --max-logprobs -1
```

Run PULSE, open http://localhost:8501 and enter the vLLM server URL (http://localhost:8000) in the sidebar:

```bash
uv run pulse
# or through Docker
docker run -p 8501:8501 karanikolopoulos/pulse:latest
```

To sign in with Hugging Face, copy `.env.example` to `.env`, fill it in, and run:

```bash
uv run --env-file .env pulse
```

#### Storage

- Guests work on a copy of the example polls, removed when the session ends.
- Signed in with Hugging Face, each user gets their own folder under `PULSE_USERS_DIR` (default `data/users/`).
- `pulse --local` works on `PULSE_EXAMPLES_DIR` (default `data/examples/`).

Both can be a local folder, a mounted bucket, or an fsspec URL such as `hf://buckets/<user>/<bucket>`.

#### Layout

<p align="center">
  <img src="assets/architecture.svg" alt="Architecture" width="66%">
</p>

```
pulse/domain        polls, scoring and guards, no I/O
pulse/ports.py      the interfaces the core depends on
pulse/application   the use cases, behind the PULSE facade
pulse/services      running, ranking and summarizing polls
pulse/adapters      vLLM through lm-eval, and file storage on fsspec
pulse_ui            the Streamlit app
```

#### Citation

```bibtex
@inproceedings{karanikolopoulos2025pulse,
  title     = {{PULSE} -- Polling Using {LLM}-based Sentiment Extraction},
  author    = {Karanikolopoulos, Christos and Papadakos, Panagiotis and Tsaparas, Panayiotis},
  booktitle = {2025 IEEE International Conference on Data Mining Workshops (ICDMW)},
  pages     = {2614--2617},
  publisher = {IEEE},
  year      = {2025},
  doi       = {10.1109/ICDMW69685.2025.00336}
}
```
