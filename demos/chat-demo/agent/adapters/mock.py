"""Deterministic local adapter for tests and offline demos."""

from __future__ import annotations

from .base import ChatTurn


class MockAdapter:
    name = "mock"

    def complete(self, *, prompt: str, history: list[ChatTurn]) -> str:
        last = history[-1].text if history else ""
        if "hi" in last.lower() or "hello" in last.lower():
            return "Hey. I am the chat-demo companion."
        return f"I heard: {last}"
