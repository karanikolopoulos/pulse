"""The model server a session talks to, and the model selected on it."""

from collections.abc import Callable

from pulse.ports import ChatModel, ModelServer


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

    def connect(self, url: str, token: str | None = None) -> None:
        """Raises ConnectionError if the server doesn't answer. Reconnect to see newly served models."""
        server = self._connect(url, token)
        models = server.models()  # once per connection, not on every page rerun
        # only now: a failed connect keeps the previous server and model
        self._server, self.model, self._models = server, None, models

    def use_model(self, model: str) -> ChatModel:
        if self._server is None:
            raise ConnectionError("Not connected: connect to a model server first.")
        self.model = self._server.open(model)
        return self.model
