"""Adapter registry for selecting LLM providers."""

from __future__ import annotations

from dataclasses import dataclass

from .base import LlmAdapter
from .mock import MockAdapter
from .openai_adapter import OpenAIAdapter


@dataclass
class AdapterRegistry:
    adapters: dict[str, LlmAdapter]
    active: str

    def get(self) -> LlmAdapter:
        return self.adapters[self.active]

    def use(self, name: str) -> bool:
        if name not in self.adapters:
            return False
        self.active = name
        return True

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self.adapters))


def build_adapter_registry(active: str = "mock",
                           openai_model: str = "gpt-4.1-mini"
                           ) -> AdapterRegistry:
    adapters: dict[str, LlmAdapter] = {
        "mock": MockAdapter(),
        "openai": OpenAIAdapter(model=openai_model),
    }
    return AdapterRegistry(
        adapters=adapters,
        active=active if active in adapters else "mock",
    )
