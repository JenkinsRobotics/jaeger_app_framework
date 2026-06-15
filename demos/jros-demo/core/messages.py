"""JROS demo bus messages — the same topic vocabulary as real JROS
(`jaeger_os/topics.py`): /act = do, /sense = happened, /sys = chassis."""

from __future__ import annotations

from dataclasses import dataclass

from app.bus.api import MessageRegistry
from app.health import NodeHealth
from app.logging import LogLine


# ── conversation (real JROS: Transcript / SpeechCommand) ───────────

@dataclass
class ChatMessage:
    """Operator → agent (the TUI/GUI input seam)."""
    text: str = ""
    source: str = "gui"      # gui | voice
    topic: str = "/act/chat"


@dataclass
class ChatReply:
    """Agent → surfaces."""
    text: str = ""
    topic: str = "/sense/chat"


@dataclass
class Transcript:
    """The STT seam — what whisper_stt publishes in real JROS."""
    text: str = ""
    topic: str = "/sense/transcript"


@dataclass
class Speech:
    """The TTS seam — what the voice node consumes (kokoro in real
    JROS; here it logs 🔊)."""
    text: str = ""
    topic: str = "/act/speech"


# ── agent / avatar state (real JROS: AnimationCommand etc.) ────────

@dataclass
class AgentState:
    state: str = "idle"      # idle | thinking | error
    topic: str = "/sense/agent_state"


@dataclass
class AvatarState:
    face: str = "🙂"
    caption: str = ""
    topic: str = "/sense/avatar"


# ── sim hardware (real JROS: MotionCommand / LightCommand) ─────────

@dataclass
class LedCommand:
    color: str = "#202020"
    pattern: str = "solid"   # solid | off
    topic: str = "/act/led"


@dataclass
class LedState:
    color: str = "#202020"
    pattern: str = "off"
    topic: str = "/sense/led"


@dataclass
class MotorCommand:
    cmd: str = "stop"        # jog | stop | crash
    speed: int = 0
    topic: str = "/act/motor"


@dataclass
class MotorState:
    speed: int = 0
    moving: bool = False
    runtime_left_s: float = 0.0
    pid: int = 0
    topic: str = "/sense/motor"


MESSAGES = MessageRegistry()
MESSAGES.register_all([
    ChatMessage, ChatReply, Transcript, Speech,
    AgentState, AvatarState,
    LedCommand, LedState, MotorCommand, MotorState,
    NodeHealth, LogLine,
])

__all__ = [
    "MESSAGES", "ChatMessage", "ChatReply", "Transcript", "Speech",
    "AgentState", "AvatarState",
    "LedCommand", "LedState", "MotorCommand", "MotorState",
]
