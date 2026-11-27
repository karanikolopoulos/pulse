from typing import Any
from collections.abc import Callable

import datasets

from lm_eval.api.task import ConfigurableTask
from lm_eval.evaluator import evaluate
from lm_eval.api.instance import Instance

from pulse.domain.poll import PulseConfig
from pulse.domain.scoring import norm_prob_diff
from pulse.domain.progress import Meter, Progress
from pulse.adapters.vllm.types import Prompt
from pulse.adapters.vllm.completions import VLLMCompletions

METRIC = "norm_prob_diff"
BUILDING = "Building prompts"


def run_poll(
    lm: VLLMCompletions,
    poll: PulseConfig,
    personas: list[dict[str, Any]] | None,
    completions: dict[str, list[str]],
    progress: Callable[[Progress], None] | None = None,
    batch_size: int = 1,
) -> list[dict[str, float]]:
    """Runs a poll with lm-eval's evaluator.

    Args:
        lm: The model to run it on.
        poll: The poll to run.
        personas: One row per persona, or None to run the poll once without a persona.
        completions: The completions to score, by alias.
        progress: Receives each prompt built, input tokenized and request answered.
        batch_size: Prompts per request.

    Returns:
        P(A) - P(B) per completion alias, one dict per persona.
    """
    meter = Meter(progress)
    task = PulseTask(
        config={
            "task": poll.name,
            "output_type": "loglikelihood",
            "doc_to_target": -1,
            "description": poll.persona,
            "doc_to_text": poll.question,
            "gen_prefix": poll.answer,
            "dataset_kwargs": {"personas": personas, "completions": completions},  # read by custom_dataset
        },
        meter=meter,
    )

    meter.start(BUILDING, total=len(task.test_docs()))
    lm.meter, lm._batch_size = meter, batch_size

    try:
        results = evaluate(
            lm=lm,
            task_dict={poll.name: task},
            write_out=True,
            log_samples=True,
            apply_chat_template=True,
            verbosity="INFO",
            confirm_run_unsafe_code=False,
        )
    finally:
        lm.meter, lm._batch_size = Meter(), 1

    return results["results"][poll.name][f"{METRIC},none"]


class PulseTask(ConfigurableTask):
    """An lm-eval task scoring each persona's completions."""

    TEST_SPLIT: str = "test"

    def __init__(self, config: dict, meter: Meter | None = None) -> None:
        self.meter = meter or Meter()
        super().__init__(config=config)

    def has_test_docs(self):
        return bool(self.test_docs)

    def test_docs(self):
        return self.dataset[self.TEST_SPLIT]

    def construct_requests(self, doc: dict, ctx: str, **kwargs) -> list[Instance] | Instance:
        kwargs.pop("apply_chat_template")
        kwargs.pop("chat_template")

        choices = self.doc_to_choice(doc)
        target_delimiter = self.config.target_delimiter
        arguments = [(ctx, f"{target_delimiter}{cont}") for cont in choices]

        request_list = [
            Instance(
                request_type="loglikelihood",
                doc=doc,
                arguments=arg,
                idx=i,
                **kwargs,
            )
            for i, arg in enumerate(arguments)
        ]

        self.meter.advance(BUILDING)
        return request_list

    def custom_dataset(self, **kwargs) -> dict[str, datasets.Dataset]:
        """One row (an lm-eval "doc") per persona, or a single row without personas."""
        personas = kwargs.get("personas")
        completions = kwargs.get("completions")

        if personas:
            dataset = datasets.Dataset.from_list(personas)
            dataset = dataset.add_column("choices", [completions] * len(dataset))
            dataset.choices = completions
        else:
            dataset = datasets.Dataset.from_list([{"choices": completions}])
            dataset.choices = completions

        return {"test": dataset}

    def download(self, dataset_kwargs: dict[str, Any] | None = None, **kwargs) -> None:
        self.dataset = self.custom_dataset(**(self.config.metadata or {}), **(self.config.dataset_kwargs or {}))

    def process_results(self, doc: dict[str, Any], results: list[Prompt]):
        alias = doc["choices"]["alias"]
        num_choices = len(alias)

        # log likelihoods of each completion, group A first
        lls = [prompt.continuation.logprob for prompt in results]
        diff = norm_prob_diff(logprobs_a=lls[:num_choices], logprobs_b=lls[num_choices:])

        return {METRIC: dict(zip(alias, diff))}

    def doc_to_choice(self, doc: Any, doc_to_choice=None) -> list[str]:
        choices = doc["choices"]
        return choices["A"] + choices["B"]

    def aggregation(self) -> dict[str, Callable[[list], Any]]:
        def _pass(arr: list) -> list:
            return arr

        return {METRIC: _pass}

    def higher_is_better(self) -> dict[str, bool]:
        return {METRIC: True}
