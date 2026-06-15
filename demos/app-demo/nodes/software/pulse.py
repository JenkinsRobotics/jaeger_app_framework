"""Pulse node — the fake sensor (software category, thread backend).

Publishes a sine sweep on ``/sense/pulse`` so every surface has live
telemetry to render the moment the app boots."""

from __future__ import annotations

import math
import time
from typing import Any

from app.node import Node
from core.messages import Pulse


class PulseNode(Node):
    def __init__(self, *, bus: Any, rate_hz: float = 10.0,
                 period_s: float = 4.0, **_: Any) -> None:
        super().__init__(bus=bus, name="pulse",
                         tick_interval_s=1.0 / max(rate_hz, 0.1))
        self.period_s = float(period_s)
        self.seq = 0

    def tick(self) -> None:
        phase = (time.monotonic() % self.period_s) / self.period_s
        value = 0.5 + 0.5 * math.sin(2 * math.pi * phase)
        self.seq += 1
        self.bus.publish(Pulse(value=round(value, 4), seq=self.seq))
        time.sleep(self._tick_interval_s)

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["seq"] = self.seq
        return base


def make_node(bus: Any, config: dict[str, Any]) -> PulseNode:
    return PulseNode(bus=bus, **config)
