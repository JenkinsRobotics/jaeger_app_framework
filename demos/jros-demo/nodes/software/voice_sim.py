"""Voice node — stand-in for the JROS voice stack
(``jaeger_os/nodes/{audio_session,stt,tts}/`` + whisper_stt +
kokoro_tts plugins). Owns both seams:

  * STT: the GUI's 🎤 button publishes ``/sense/transcript`` — in
    real JROS that's whisper's output; the agent treats it exactly
    like typed chat.
  * TTS: consumes ``/act/speech`` (the agent's replies) and "speaks"
    them into the log — in real JROS that's Kokoro out the speakers.
"""

from __future__ import annotations

from typing import Any

from app.logging import log
from app.node import Node
from core.messages import Speech


class VoiceSimNode(Node):
    def __init__(self, *, bus: Any, **_: Any) -> None:
        super().__init__(bus=bus, name="voice", tick_interval_s=0.2)
        self.spoken = 0

    def setup(self) -> None:
        self.bus.subscribe("/act/speech", self._on_speech)

    def _on_speech(self, msg: Speech) -> None:
        self.spoken += 1
        first_line = msg.text.splitlines()[0][:80]
        log("voice", f"🔊 “{first_line}”", bus=self.bus)

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["utterances"] = self.spoken
        return base


def make_node(bus: Any, config: dict[str, Any]) -> VoiceSimNode:
    return VoiceSimNode(bus=bus, **config)
