"""Tier-1 chat agent loop — the CORE (not a node).

Built as a **Core**: initialized on the OS main thread, running turns on its
own worker thread (the format's Tier-1 host/core role).
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

from app.core import Core
from core.memory import Memory
from core.messages import AgentState, ChatMessage, ChatReply
from core.safety import check_command

from ..adapters import build_adapter_registry
from ..adapters.base import ChatTurn
from ..prompts.assemble import build_prompt
from ..tools.registry import build_tools, match_tool


class ChatAgentCore(Core):
    def __init__(self, *, bus: Any, persona: str = "Mochi-chat",
                 adapter: str = "mock", openai_model: str = "gpt-4.1-mini",
                 thinking_delay_s: float = 0.05, **_: Any) -> None:
        super().__init__(bus=bus)            # asserts the OS main thread
        self.persona = persona
        self.thinking_delay_s = float(thinking_delay_s)
        self.adapters = build_adapter_registry(
            active=adapter, openai_model=openai_model)
        self.memory = Memory()
        self.tools = build_tools(self)
        self._inbox: "queue.Queue[ChatMessage]" = queue.Queue()
        self.history: list[ChatTurn] = []
        self.turns = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def setup(self) -> None:
        self.bus.subscribe("/act/chat", self._on_chat)
        self._thread = threading.Thread(
            target=self._loop, name="agent-core", daemon=True)
        self._thread.start()
        self.bus.publish(AgentState(state="idle", adapter=self.adapters.active))

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self.memory.flush()
        self.bus.publish(AgentState(state="idle", adapter=self.adapters.active))

    def _on_chat(self, msg: ChatMessage) -> None:
        self._inbox.put(msg)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                msg = self._inbox.get(timeout=0.05)
            except queue.Empty:
                continue
            self.turns += 1
            self.bus.publish(
                AgentState(state="thinking", adapter=self.adapters.active))
            time.sleep(self.thinking_delay_s)
            try:
                reply = self._respond(msg.text)
            except Exception as exc:  # noqa: BLE001 - bad turn cannot kill tier 1
                reply = f"(turn failed: {type(exc).__name__}: {exc})"
                self.bus.publish(
                    AgentState(state="error", adapter=self.adapters.active))
            self.history.append(ChatTurn("user", msg.text))
            self.history.append(ChatTurn("assistant", reply))
            self.bus.publish(
                ChatReply(text=reply, adapter=self.adapters.active))
            self.bus.publish(
                AgentState(state="idle", adapter=self.adapters.active))

    def _respond(self, text: str) -> str:
        verdict = check_command(text)
        if verdict is not None:
            return verdict
        tool, args = match_tool(self.tools, text)
        if tool is not None:
            return tool.fn(args)
        prompt = build_prompt(self.persona, self.memory.recall(), self.tools)
        return self.adapters.get().complete(
            prompt=prompt, history=[*self.history, ChatTurn("user", text)])

    def health(self) -> dict[str, Any]:
        return {"turns": self.turns, "adapter": self.adapters.active,
                "memory_entries": self.memory.count()}


def make_core(bus: Any, config: dict[str, Any]) -> ChatAgentCore:
    return ChatAgentCore(bus=bus, **config)
