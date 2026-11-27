import re
import json

from pulse.domain.poll import Status, PulseResults
from pulse.adapters.storage.files import Files, stem

FOLDER = "results"


class ResultRepository:
    """Poll results, one JSON file per poll and model under results/, loaded at start-up."""

    def __init__(self, files: Files):
        self.files = files
        self._results: dict[str, PulseResults] = {}

        for path in files.glob(FOLDER, "*.json"):
            data = json.loads(files.read(path))
            self._results[stem(path)] = PulseResults(
                task=data["task"],
                model=data["model"],
                metrics=data["metrics"],
                dataset={
                    "personas": data.get("personas", {}),
                    "completions": data.get("completions", {}),
                },
            )

    def all(self) -> list[PulseResults]:
        return list(self._results.values())

    def save(self, results: PulseResults) -> None:
        key = _key(results.task, results.model)

        payload = {
            "task": results.task,
            "model": results.model,
            "personas": results.personas,
            "completions": results.completions,
            "metrics": results.metrics,
        }
        self.files.write(
            self._path(key),
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
            ),
        )
        self._results[key] = results

    def delete(self, task: str, model: str) -> Status:
        key = _key(task, model)

        if key not in self._results:
            return Status.NOT_FOUND
        self.files.remove(self._path(key))
        del self._results[key]

        return Status.OK

    def _path(self, key: str) -> str:
        return self.files.path(FOLDER, f"{key}.json")


def _key(task: str, model: str) -> str:
    """The file name of a poll's results on `model`."""
    return f"{task}-{re.sub(r'[\"<>:/|\\?*\[\]]+', '__', model)}"
