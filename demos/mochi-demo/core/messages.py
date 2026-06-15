"""Mochi demo bus messages. Real Mochi uses dotted byte topics
(``node.<id>.frame`` — `Mochi/transport/topics.py`); the format's
``/act /sense /sys`` vocabulary replaces them."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.bus.api import MessageRegistry
from app.health import NodeHealth
from app.logging import LogLine


@dataclass
class Frame:
    """One rendered frame from the animation node — RGB888 ints,
    row-major. ~3 KB JSON at 32×16; the real Mochi ships raw pixel
    buffers the same way, broker-mediated."""
    pixels: list[int] = field(default_factory=list)
    width: int = 0
    height: int = 0
    seq: int = 0
    mode: str = ""
    topic: str = "/sense/frame"


@dataclass
class ModeCommand:
    """The Library: pick an animation mode (Mochi's Mode On/Off)."""
    mode: str = "off"        # rainbow | scanner | pulse | sparkle | off
    color: str = "#1e88e5"   # pulse color
    topic: str = "/act/mode"


@dataclass
class ScriptCommand:
    """MochiScript Run / Stop."""
    action: str = "run"      # run | stop
    name: str = ""           # scripts/<name>.mscript
    topic: str = "/act/script"


@dataclass
class DisplayConfig:
    """Settings → Renderer (brightness, live)."""
    brightness: float = 1.0
    topic: str = "/act/display"


MESSAGES = MessageRegistry()
MESSAGES.register_all([
    Frame, ModeCommand, ScriptCommand, DisplayConfig,
    NodeHealth, LogLine,
])

__all__ = ["MESSAGES", "Frame", "ModeCommand", "ScriptCommand",
           "DisplayConfig"]
