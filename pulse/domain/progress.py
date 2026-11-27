import time

from dataclasses import dataclass
from collections.abc import Callable

from tqdm import tqdm

BAR_FORMAT = "{desc} {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]"


@dataclass(frozen=True)
class Progress:
    stage: str
    done: int
    total: int
    elapsed: float  # seconds since the stage started

    @property
    def fraction(self) -> float:
        return self.done / self.total if self.total else 1.0

    def __str__(self) -> str:
        """As tqdm prints it, without the bar: "Requesting API 640/1938 [00:19<00:39, 33.16it/s]"."""
        return tqdm.format_meter(self.done, self.total, self.elapsed, prefix=self.stage, bar_format=BAR_FORMAT)


class Meter:
    """Counts the stages of a run and reports each step.

    Args:
        report: Receives each step's Progress. Without it, nothing is reported.
        clock: The time in seconds, for timing each stage from its start.
    """

    def __init__(
        self, report: Callable[[Progress], None] | None = None, clock: Callable[[], float] = time.perf_counter
    ):
        self._report = report
        self._clock = clock
        self._stages: dict[str, tuple[int, float]] = {}  # each stage's total and start
        self._done: dict[str, int] = {}

    def start(self, stage: str, total: int) -> None:
        """Starts `stage` with `total` steps, timed from now."""
        self._stages[stage], self._done[stage] = (total, self._clock()), 0
        self._emit(stage)

    def advance(self, stage: str, n: int = 1) -> None:
        """Adds `n` done steps to `stage`."""
        self._done[stage] = self._done.get(stage, 0) + n
        self._emit(stage)

    def _emit(self, stage: str) -> None:
        report = self._report
        if report is None:
            return
        total, start = self._stages[stage]
        report(Progress(stage=stage, done=self._done[stage], total=total, elapsed=self._clock() - start))
