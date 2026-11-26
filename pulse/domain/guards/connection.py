from typing import NamedTuple
from dataclasses import dataclass
from collections.abc import Iterator

from pulse.domain.guards.base import Clause, Guards


class ConnectionState(NamedTuple):
    """What the session knows about its model server."""

    connected: bool
    model: str | None  # the selected model's id
    chat_template: bool


@dataclass(frozen=True)
class ConnectionGuards(Guards):
    """Passes when the session can talk to a chat model."""

    connection: ConnectionState  # the session's model server

    def __iter__(self) -> Iterator[Clause]:
        yield self.is_connected
        yield self.has_selected_model
        yield self.has_chat_template

    @property
    def is_connected(self) -> Clause:
        return Clause(
            ok=self.connection.connected,
            code="NOT_CONNECTED",
            msg="Enter OpenAI compatible server credentials.",
        )

    @property
    def has_selected_model(self) -> Clause:
        return Clause(
            ok=bool(self.connection.model),
            code="NO_MODEL",
            msg="Select one of the available models.",
        )

    @property
    def has_chat_template(self) -> Clause:
        return Clause(
            ok=self.connection.chat_template,
            code="NO_CHAT_TEMPLATE",
            msg="Selected model has no chat template.",
        )
