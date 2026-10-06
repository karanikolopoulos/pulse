"""The model server a session talks to, and the model selected on it."""

from collections.abc import Callable

from pulse.ports import ChatModel, ModelServer


class ModelConnection:
    def __init__(self, connect: Callable[[str, str | None], ModelServer]):
        """`connect(url, token)` opens a model server, e.g. `VLLMConnection.connect`."""
        self._connect = connect
        self.server: ModelServer | None = None
        self.model: ChatModel | None = None
        self._models: list[str] = []

    def connect(self, url: str, token: str | None = None) -> None:
        """Raises ConnectionError if the server doesn't answer. Reconnect to see newly served models."""
        self.server = self._connect(url, token)
        self.model = None
        self._models = self.server.models()  # once per connection, not on every page rerun

    def models(self) -> list[str]:
        return self._models

    def use_model(self, model: str) -> ChatModel:
        self.model = self.server.open(model)
        return self.model

    @property
    def is_connected(self) -> bool:
        return self.server is not None
