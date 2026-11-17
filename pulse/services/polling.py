from pulse.ports import Storage, PollRunner
from pulse.domain.poll import PulseResults


def run_poll(runner: PollRunner, storage: Storage, poll_name: str) -> PulseResults:
    """Runs a saved poll and stores its results, together with the inputs it was run on."""
    poll = storage.get_poll(poll_name)
    tables = poll.tables
    personas = storage.get_table("personas", tables.personas).to_dict(orient="records") if tables.personas else None
    completions = storage.get_table("completions", tables.completions).to_dict(orient="list")

    results = PulseResults(
        task=poll.name,
        model=runner.model,
        metrics=runner.run_poll(poll=poll, personas=personas, completions=completions),
        dataset={"personas": personas, "completions": completions},
    )
    storage.save_results(results)

    return results
