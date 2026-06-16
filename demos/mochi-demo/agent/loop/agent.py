"""Mochi's agent loop, as the Tier-1 CORE (not a node).

Follows the JROS agent baseline: chat/context enters here, the agent emits
replies and typed emotion intents, and the animation node owns how those
intents become pixels. Built as a **Core** — initialized on the OS main thread,
running turns on its own worker thread (the format's Tier-1 host/core role).
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

from app.core import Core
from core.messages import AgentState, ChatMessage, ChatReply, EmotionCommand

from ..prompts.assemble import persona_reply
from ..tools.registry import build_tools, match_tool


class MochiAgentCore(Core):
    def __init__(self, *, bus: Any, persona: str = "Mochi-demo",
                 thinking_delay_s: float = 0.25, **_: Any) -> None:
        super().__init__(bus=bus)            # asserts the OS main thread
        self.persona = persona
        self.thinking_delay_s = float(thinking_delay_s)
        self.tools = build_tools(self)
        self._inbox: "queue.Queue[str]" = queue.Queue()
        self.turns = 0
        self.last_emotion = "calm"
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def setup(self) -> None:
        self.bus.subscribe("/act/chat", self._on_chat)
        self._thread = threading.Thread(
            target=self._loop, name="agent-core", daemon=True)
        self._thread.start()
        self.bus.publish(AgentState(state="idle", emotion=self.last_emotion))

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self.bus.publish(AgentState(state="idle", emotion=self.last_emotion))

    def _on_chat(self, msg: ChatMessage) -> None:
        self._inbox.put(msg.text)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                text = self._inbox.get(timeout=0.05)
            except queue.Empty:
                continue
            self.turns += 1
            self.bus.publish(
                AgentState(state="thinking", emotion=self.last_emotion))
            time.sleep(self.thinking_delay_s)
            try:
                reply, emotion = self._respond(text)
            except Exception as exc:  # noqa: BLE001 - one bad turn cannot kill tier 1
                reply = f"(turn failed: {type(exc).__name__}: {exc})"
                emotion = "confused"
                self.bus.publish(AgentState(state="error", emotion=emotion))
            self.set_emotion(emotion)
            self.bus.publish(ChatReply(text=reply, emotion=emotion))
            self.bus.publish(
                AgentState(state="idle", emotion=self.last_emotion))

    def _respond(self, text: str) -> tuple[str, str]:
        tool, args = match_tool(self.tools, text)
        if tool is not None:
            return tool.fn(args)
        return persona_reply(self.persona, text, self.tools)

    def set_emotion(self, emotion: str, intensity: float = 0.8) -> None:
        self.last_emotion = emotion
        self.bus.publish(EmotionCommand(emotion=emotion, intensity=intensity))

    def health(self) -> dict[str, Any]:
        return {"turns": self.turns, "persona": self.persona,
                "emotion": self.last_emotion}


def make_core(bus: Any, config: dict[str, Any]) -> MochiAgentCore:
    return MochiAgentCore(bus=bus, **config)
