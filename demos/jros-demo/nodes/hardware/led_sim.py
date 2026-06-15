"""LED node — stands where JP01's AVC01 light node stands
(``jaeger_os/nodes/hardware/light/`` driving NeoPixels through the
hardware toolbox). Hardware category because the real one owns a
wire; the sim's "wire" is the GUI dot. Blanks on teardown — the
LightAdapter contract."""

from __future__ import annotations

import time
from typing import Any

from app.node import Node
from core.messages import LedCommand, LedState


class LedSimNode(Node):
    def __init__(self, *, bus: Any, refresh_s: float = 1.0,
                 **_: Any) -> None:
        super().__init__(bus=bus, name="led",
                         tick_interval_s=float(refresh_s))
        self._color, self._pattern = "#202020", "off"
        self.commands_seen = 0

    def setup(self) -> None:
        self.bus.subscribe("/act/led", self._on_command)

    def _on_command(self, msg: LedCommand) -> None:
        self.commands_seen += 1
        self._pattern = msg.pattern
        self._color = "#202020" if msg.pattern == "off" else msg.color
        self._publish()

    def tick(self) -> None:
        self._publish()
        time.sleep(self._tick_interval_s)

    def _publish(self) -> None:
        self.bus.publish(LedState(color=self._color,
                                  pattern=self._pattern))

    def teardown(self) -> None:
        self.bus.publish(LedState(color="#202020", pattern="off"))

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["commands_seen"] = self.commands_seen
        return base


def make_node(bus: Any, config: dict[str, Any]) -> LedSimNode:
    return LedSimNode(bus=bus, **config)
