"""LED-sim node (software category, thread backend).

The "hardware light" worker: consumes ``/act/led`` commands, holds
the LED state, republishes ``/sense/led`` — same shape as a real
NeoPixel node, with a widget instead of a wire."""

from __future__ import annotations

import time
from typing import Any

from app.node import Node
from core.messages import LedCommand, LedState


class LedSimNode(Node):
    def __init__(self, *, bus: Any, refresh_s: float = 1.0,
                 **_: Any) -> None:
        super().__init__(bus=bus, name="ledsim",
                         tick_interval_s=float(refresh_s))
        self._color = "#202020"
        self._pattern = "off"
        self.commands_seen = 0

    def setup(self) -> None:
        self.bus.subscribe("/act/led", self._on_command)

    def _on_command(self, msg: LedCommand) -> None:
        self.commands_seen += 1
        self._pattern = msg.pattern
        self._color = "#202020" if msg.pattern == "off" else msg.color
        self._publish_state()

    def tick(self) -> None:
        self._publish_state()        # steady refresh for late joiners
        time.sleep(self._tick_interval_s)

    def _publish_state(self) -> None:
        self.bus.publish(LedState(color=self._color,
                                  pattern=self._pattern))

    def teardown(self) -> None:
        # Blank on shutdown — no post-crash "still glowing".
        self.bus.publish(LedState(color="#202020", pattern="off"))

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["commands_seen"] = self.commands_seen
        base["pattern"] = self._pattern
        return base


def make_node(bus: Any, config: dict[str, Any]) -> LedSimNode:
    return LedSimNode(bus=bus, **config)
