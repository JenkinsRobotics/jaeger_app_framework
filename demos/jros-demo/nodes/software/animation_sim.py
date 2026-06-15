"""Animation node — stand-in for ``jaeger_os/nodes/animation/``
(Lilith's face: adapters, timelines, the FrameBridge WebSocket to the
Swift renderer). The real one is the Tier-3 contract reference
("hardware light"); this one maps agent state to a face the GUI
renders. Same seam, one emoji instead of a frame pipeline."""

from __future__ import annotations

import time
from typing import Any

from app.node import Node
from core.messages import AgentState, AvatarState

_FACES = {
    "idle": ("🙂", "ready"),
    "thinking": ("💭", "thinking…"),
    "error": ("😵", "turn failed"),
}


class AnimationSimNode(Node):
    def __init__(self, *, bus: Any, refresh_s: float = 0.5,
                 **_: Any) -> None:
        super().__init__(bus=bus, name="animation",
                         tick_interval_s=float(refresh_s))
        self._face, self._caption = _FACES["idle"]
        self.frames = 0

    def setup(self) -> None:
        self.bus.subscribe("/sense/agent_state", self._on_state)

    def _on_state(self, msg: AgentState) -> None:
        self._face, self._caption = _FACES.get(msg.state, _FACES["idle"])
        self._publish()

    def tick(self) -> None:
        self._publish()                 # steady refresh for late joiners
        time.sleep(self._tick_interval_s)

    def _publish(self) -> None:
        self.frames += 1
        self.bus.publish(AvatarState(face=self._face,
                                     caption=self._caption))

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["frames"] = self.frames
        base["face"] = self._face
        return base


def make_node(bus: Any, config: dict[str, Any]) -> AnimationSimNode:
    return AnimationSimNode(bus=bus, **config)
