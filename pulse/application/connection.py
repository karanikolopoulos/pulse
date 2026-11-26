"""The model server a session talks to, and the model selected on it."""

import time
import logging

from collections.abc import Callable

from pulse.ports import ChatModel, ModelServer
from pulse.domain.guards import Clause, ConnectionState, ConnectionGuards

_LOGGER = logging.getLogger(__name__)


class ModelConnection:
    def __init__(self, connect: Callable[[str, str | None], ModelServer]):
        """`connect(url, token)` opens a model server, e.g. `VLLMConnection.connect`."""
        self._connect = connect
        self._server: ModelServer | None = None
        self.model: ChatModel | None = None
        self._models: list[str] = []

    @property
    def models(self) -> list[str]:
        """The server's models when it was connected; reconnect to see newly served ones."""
        return self._models

    @property
    def is_connected(self) -> bool:
        return self._server is not None

    def alive(self) -> bool:
        """Whether the connected server answers right now; False when not connected."""
        return self._server is not None and self._server.alive()

    @property
    def state(self) -> ConnectionState:
        return ConnectionState(
            connected=self.is_connected,
            model=self.model.model if self.model else None,
            chat_template=self.model is not None and self.model.has_chat_template,
        )

    def check(self) -> Clause | None:
        return ConnectionGuards(self.state).first_error

    def ping(self, url: str, token: str | None = None) -> float:
        """Seconds the server at `url` takes to answer, without connecting to it; raises ConnectionError saying why
        it doesn't."""
        start = time.perf_counter()
        self._connect(url, token)
        return time.perf_counter() - start

    def connect(self, url: str, token: str | None = None) -> None:
        """Raises ConnectionError if the server doesn't answer. Reconnect to see newly served models."""
        server = self._connect(url, token)
        models = server.models()  # once per connection, not on every page rerun
        # only now: a failed connect keeps the previous server and model
        self._server, self.model, self._models = server, None, models
        _LOGGER.info("Connected to %s, serving %s", url, ", ".join(models))

    def use_model(self, model: str) -> ChatModel:
        if self._server is None:
            raise ConnectionError("Not connected: connect to a model server first.")
        self.model = self._server.open(model)
        return self.model

    def drop_model(self) -> None:
        """No model in use until one is chosen again; the server stays connected."""
        self.model = None
