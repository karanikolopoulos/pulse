import time
import logging

from collections.abc import Callable

from pulse.ports import Storage, PollRunner
from pulse.domain.poll import PulseResults
from pulse.domain.progress import Progress

_LOGGER = logging.getLogger(__name__)


def run_poll(
    runner: PollRunner,
    storage: Storage,
    poll_name: str,
    progress: Callable[[Progress], None] | None = None,
    batch_size: int = 1,
) -> PulseResults:
    """Runs a saved poll and stores its results, together with the inputs it was run on."""
    poll = storage.get_poll(poll_name)
    tables = poll.tables
    personas = storage.get_table("personas", tables.personas).to_dict(orient="records") if tables.personas else None
    completions = storage.get_table("completions", tables.completions).to_dict(orient="list")

    rows, pairs = len(personas) if personas else 1, len(completions["alias"])
    _LOGGER.info(
        "Running poll %r on %s: %d persona rows, %d completion pairs, batch size %d",
        poll.name,
        runner.model,
        rows,
        pairs,
        batch_size,
    )
    start = time.perf_counter()
    metrics = runner.run_poll(
        poll=poll, personas=personas, completions=completions, progress=progress, batch_size=batch_size
    )
    _LOGGER.info("Ran poll %r on %s in %.0f s", poll.name, runner.model, time.perf_counter() - start)

    results = PulseResults(
        task=poll.name,
        model=runner.model,
        metrics=metrics,
        dataset={"personas": personas, "completions": completions},
    )
    storage.save_results(results)

    return results
