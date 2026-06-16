"""OpenAI adapter slot.

This demo does not make network calls. The class is intentionally present so
apps have a stable place to wire the real OpenAI client without changing the
agent loop or GUI.
"""

from __future__ import annotations

from .base import ChatTurn


class OpenAIAdapter:
    name = "openai"

    def __init__(self, *, model: str = "gpt-4.1-mini") -> None:
        self.model = model

    def complete(self, *, prompt: str, history: list[ChatTurn]) -> str:
        last = history[-1].text if history else ""
        return (
            f"[openai adapter placeholder: {self.model}] "
            f"Would answer using prompt '{prompt[:48]}' and user text: {last}"
        )
