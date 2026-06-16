"""Adapter contract for model providers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChatTurn:
    role: str
    text: str


class LlmAdapter(Protocol):
    name: str

    def complete(self, *, prompt: str, history: list[ChatTurn]) -> str:
        """Return assistant text for a turn."""
