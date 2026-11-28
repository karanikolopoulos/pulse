import time

from streamlit.delta_generator import DeltaGenerator

from pulse.domain.progress import Progress


class ProgressBars:
    """One progress bar per stage of a run, redrawn at most every `interval` seconds."""

    def __init__(self, container: DeltaGenerator, interval: float = 0.1):
        self._container = container
        self._interval = interval
        self._bars: dict[str, DeltaGenerator] = {}
        self._drawn = 0.0

    def __call__(self, progress: Progress) -> None:
        now = time.monotonic()
        bar = self._bars.get(progress.stage)
        if bar is None:
            bar = self._bars[progress.stage] = self._container.progress(0.0)
        elif progress.done < progress.total and now - self._drawn < self._interval:
            return
        bar.progress(progress.fraction, text=str(progress))
        self._drawn = now
