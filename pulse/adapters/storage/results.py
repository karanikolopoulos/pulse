"""Poll results, one JSON file per poll and model under results/."""

import re
import json

from typing import Final

from pulse.domain.poll import PulseResults
from pulse.adapters.storage.files import Files, stem

FOLDER: Final = "results"


class ResultRepository:
    """Loads every result at start-up; saving a poll's results again for the same model replaces them."""

    def __init__(self, files: Files):
        self.files = files
        self._results: dict[str, PulseResults] = {}
        for path in files.glob(FOLDER, "*.json"):
            data = json.loads(files.read(path))
            self._results[stem(path)] = PulseResults(
                task=data["task"],
                model=data["model"],
                metrics=data["metrics"],
                dataset={"personas": data.get("personas", {}), "completions": data.get("completions", {})},
            )

    def all(self) -> list[PulseResults]:
        return list(self._results.values())

    def save(self, results: PulseResults) -> None:
        model = re.sub(r"[\"<>:/|\\?*\[\]]+", "__", results.model)  # same file names as lm-eval's sanitizer
        key = f"{results.task}-{model}"

        payload = {
            "task": results.task,
            "model": results.model,
            "personas": results.personas,
            "completions": results.completions,
            "metrics": results.metrics,
        }
        self.files.write(self.files.path(FOLDER, f"{key}.json"), json.dumps(payload, indent=2, ensure_ascii=False))
        self._results[key] = results
