"""The optional LLM peer node — STAND-IN for Mochi's ``agent/llm/node.py``
(a plugin subprocess that loads a model and chats over broker topics).

Ships ``enabled = false`` in jaeger.toml — Mochi's headline pattern,
made supervisable: it appears in the node table as "off"; press
Start and it runs (and just says so in the log — no model here).
"""

from __future__ import annotations

import time
from typing import Any

from app.logging import log
from app.node import Node


class LlmStubNode(Node):
    def __init__(self, *, bus: Any, **_: Any) -> None:
        super().__init__(bus=bus, name="llm", tick_interval_s=5.0)

    def setup(self) -> None:
        log("llm", "stub online — real Mochi would load a model here "
            "(agent/llm). I exist to demonstrate enabled=false → "
            "manual Start.", bus=self.bus)

    def tick(self) -> None:
        time.sleep(self._tick_interval_s)


def make_node(bus: Any, config: dict[str, Any]) -> LlmStubNode:
    return LlmStubNode(bus=bus, **config)
