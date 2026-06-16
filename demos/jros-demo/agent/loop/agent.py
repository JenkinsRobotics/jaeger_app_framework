"""The agent loop, as the Tier-1 CORE (not a node).

Real JROS: ``jaeger_os/agent/loop/jaeger_agent.py`` (the 900-line
format→call→parse→dispatch loop), hosted by ``jaeger_os/core/host.py`` as the
manifest ``[core]``. Here: a rule-based stand-in with the same skeleton, but
built as a **Core** to demonstrate the format's Tier-1 role — it initializes on
the OS **main thread** (``Core.__init__`` asserts it) and runs turns on its
**own** worker thread, exactly like a real local-model brain would.

    inbox (chat + voice transcripts, queued OFF the bus thread)
      → think (fake latency, avatar shows it)
      → tool dispatch (agent/tools registry → bus → nodes)
      → reply (chat + /act/speech for the voice node)
      → memory append (core/memory)

Tier-1 rules: only the agent publishes ``ChatReply``; state-of-record (memory)
lives here, not in nodes; the core is identity-critical — not a restartable
worker node.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

from app.core import Core
from core.memory import Memory
from core.safety import check_command
from core.messages import (
    AgentState,
    ChatMessage,
    ChatReply,
    Speech,
    Transcript,
)

from ..prompts.assemble import persona_reply
from ..tools.registry import build_tools, match_tool


class AgentCore(Core):
    def __init__(self, *, bus: Any, persona: str = "Lilith-demo",
                 thinking_delay_s: float = 0.6, **_: Any) -> None:
        super().__init__(bus=bus)            # asserts the OS main thread
        self.persona = persona
        self.thinking_delay_s = float(thinking_delay_s)
        self.memory = Memory()
        self.tools = build_tools(self)
        self._inbox: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self.node_health: dict[str, dict] = {}   # read-only cache
        self.turns = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ── lifecycle (called by the chassis on the MAIN thread) ─────

    def setup(self) -> None:
        self.bus.subscribe("/act/chat", self._on_chat)
        self.bus.subscribe("/sense/transcript", self._on_transcript)
        self.bus.subscribe("/sys/node_health", self._on_health)
        # The core's OWN worker thread — turns run here, off the main thread
        # (init on main, generate on a worker: the Tier-1 pattern).
        self._thread = threading.Thread(
            target=self._loop, name="agent-core", daemon=True)
        self._thread.start()
        self.bus.publish(AgentState(state="idle"))

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self.memory.flush()
        self.bus.publish(AgentState(state="idle"))

    # ── bus → inbox (runs on the bus delivery thread) ────────────

    def _on_chat(self, msg: ChatMessage) -> None:
        self._inbox.put(("chat", msg.text))

    def _on_transcript(self, msg: Transcript) -> None:
        self._inbox.put(("voice", msg.text))     # STT seam = same inbox

    def _on_health(self, msg: Any) -> None:
        self.node_health[msg.node] = {
            "state": msg.state, **(msg.details or {}),
        }

    # ── the loop (one turn per inbox item, the core's worker thread) ──

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                source, text = self._inbox.get(timeout=0.05)
            except queue.Empty:
                continue
            self.turns += 1
            self.bus.publish(AgentState(state="thinking"))
            time.sleep(self.thinking_delay_s)    # the fake model latency
            try:
                reply = self._respond(text)
            except Exception as exc:  # noqa: BLE001 — a bad turn never kills tier 1
                reply = f"(turn failed: {type(exc).__name__}: {exc})"
                self.bus.publish(AgentState(state="error"))
            self.memory.append(source, text, reply)
            self.bus.publish(ChatReply(text=reply))   # only the agent replies
            self.bus.publish(Speech(text=reply))       # the TTS seam
            self.bus.publish(AgentState(state="idle"))

    def _respond(self, text: str) -> str:
        # Safety gate first (real JROS: core/safety permission tiers).
        verdict = check_command(text)
        if verdict is not None:
            return verdict
        # Tool dispatch (real JROS: schema-validated tool registry).
        tool, args = match_tool(self.tools, text)
        if tool is not None:
            return tool.fn(args)
        # No tool matched — persona reply (real JROS: the LLM).
        return persona_reply(self.persona, text, self.tools)

    def health(self) -> dict[str, Any]:
        return {
            "turns": self.turns,
            "memory_entries": self.memory.count(),
            "persona": self.persona,
        }


def make_core(bus: Any, config: dict[str, Any]) -> AgentCore:
    return AgentCore(bus=bus, **config)
