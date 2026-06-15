"""Motor node — SUBPROCESS, standing where JP01's MC01 node stands
(``jaeger_os/nodes/hardware/motor/`` over the hardware toolbox).
Crash-isolated: kill it (ask the agent: “crash motor force”) and the
supervisor's on_failure policy restarts it while Lilith-demo, the
LED, and the GUI never blink. Jog auto-neutralizes after max_run_s —
the MC01 firmware-clamp habit."""

from __future__ import annotations

import os
import time
from typing import Any

from app.node import Node
from core.messages import MotorCommand, MotorState


class MotorSimNode(Node):
    def __init__(self, *, bus: Any, max_run_s: float = 2.0,
                 telemetry_hz: float = 5.0, **_: Any) -> None:
        super().__init__(bus=bus, name="motor",
                         tick_interval_s=1.0 / max(telemetry_hz, 0.1))
        self.max_run_s = float(max_run_s)
        self._speed = 0
        self._stop_at: float | None = None

    def setup(self) -> None:
        self.bus.subscribe("/act/motor", self._on_command)

    def _on_command(self, msg: MotorCommand) -> None:
        if msg.cmd == "crash":
            os._exit(1)
        if msg.cmd == "stop":
            self._speed, self._stop_at = 0, None
        elif msg.cmd == "jog":
            self._speed = max(-100, min(100, int(msg.speed)))
            self._stop_at = time.monotonic() + self.max_run_s

    def tick(self) -> None:
        if self._stop_at is not None and time.monotonic() >= self._stop_at:
            self._speed, self._stop_at = 0, None
        left = (max(0.0, self._stop_at - time.monotonic())
                if self._stop_at else 0.0)
        self.bus.publish(MotorState(
            speed=self._speed, moving=self._speed != 0,
            runtime_left_s=round(left, 2), pid=os.getpid(),
        ))
        time.sleep(self._tick_interval_s)

    def teardown(self) -> None:
        self.bus.publish(MotorState(speed=0, moving=False,
                                    pid=os.getpid()))

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["speed"] = self._speed
        base["pid"] = os.getpid()
        return base


if __name__ == "__main__":
    from app.child import child_main
    from core.messages import MESSAGES
    child_main(lambda bus, config: MotorSimNode(bus=bus, **config),
               registry=MESSAGES)
