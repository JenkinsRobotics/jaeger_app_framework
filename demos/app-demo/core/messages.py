"""Demo bus messages. /act = do something, /sense = something
happened, /sys/* belong to the chassis (health, log)."""

from __future__ import annotations

from dataclasses import dataclass

from app.bus.api import MessageRegistry
from app.health import NodeHealth
from app.logging import LogLine


@dataclass
class Pulse:
    """The fake sensor — a sine sweep from the pulse node."""
    value: float = 0.0       # 0..1
    seq: int = 0
    topic: str = "/sense/pulse"


@dataclass
class LedCommand:
    color: str = "#202020"   # "#rrggbb"
    pattern: str = "solid"   # solid | pulse | off
    topic: str = "/act/led"


@dataclass
class LedState:
    color: str = "#202020"
    pattern: str = "off"
    topic: str = "/sense/led"


@dataclass
class MotorCommand:
    cmd: str = "stop"        # jog | stop | crash (crash = demo button)
    speed: int = 0           # -100..100
    topic: str = "/act/motor"


@dataclass
class MotorState:
    speed: int = 0
    moving: bool = False
    runtime_left_s: float = 0.0
    pid: int = 0             # so a supervised restart is visible
    topic: str = "/sense/motor"


MESSAGES = MessageRegistry()
MESSAGES.register_all([
    Pulse, LedCommand, LedState, MotorCommand, MotorState,
    NodeHealth, LogLine,
])

__all__ = [
    "MESSAGES", "Pulse", "LedCommand", "LedState",
    "MotorCommand", "MotorState",
]
