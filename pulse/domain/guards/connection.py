"""A model server is connected and a usable chat model is selected."""

from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.guards.base import Clause, Guards


@dataclass(frozen=True)
class ConnectionGuards(Guards):
    """A server is connected and a chat model is selected."""

    connected: bool
    model: str | None
    chat_template: bool

    @property
    def is_connected(self) -> Clause:
        return Clause(
            ok=self.connected,
            code="NOT_CONNECTED",
            msg="Enter OpenAI compatible server credentials.",
        )

    @property
    def has_selected_model(self) -> Clause:
        return Clause(
            ok=bool(self.model),
            code="NO_MODEL",
            msg="Select one of the available models.",
        )

    @property
    def has_chat_template(self) -> Clause:
        return Clause(
            ok=self.chat_template,
            code="NO_CHAT_TEMPLATE",
            msg="Selected model has no chat template.",
        )

    def __iter__(self) -> Iterator[Clause]:
        yield self.is_connected
        yield self.has_selected_model
        yield self.has_chat_template
