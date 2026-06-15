"""The agent loop, as a tier-1 node.

Real JROS: ``jaeger_os/agent/loop/jaeger_agent.py`` (the 900-line
format→call→parse→dispatch loop). Here: a rule-based stand-in with
the same skeleton —

    inbox (chat + voice transcripts, queued OFF the bus thread)
      → think (fake latency, avatar shows it)
      → tool dispatch (agent/tools registry → bus → nodes)
      → reply (chat + /act/speech for the voice node)
      → memory append (core/memory)

Tier-1 rules from the daemon brief hold even in placeholder form:
only the agent speaks as the agent (nodes never publish ChatReply),
and state-of-record (memory) lives here, not in nodes.
"""

from __future__ import annotations

import queue
import time
from typing import Any

from app.node import Node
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


class AgentNode(Node):
    def __init__(self, *, bus: Any, persona: str = "Lilith-demo",
                 thinking_delay_s: float = 0.6, **_: Any) -> None:
        super().__init__(bus=bus, name="agent", tick_interval_s=0.05)
        self.persona = persona
        self.thinking_delay_s = float(thinking_delay_s)
        self.memory = Memory()
        self.tools = build_tools(self)
        self._inbox: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self.node_health: dict[str, dict] = {}   # read-only cache
        self.turns = 0

    # ── wiring ───────────────────────────────────────────────────

    def setup(self) -> None:
        self.bus.subscribe("/act/chat", self._on_chat)
        self.bus.subscribe("/sense/transcript", self._on_transcript)
        self.bus.subscribe("/sys/node_health", self._on_health)
        self.bus.publish(AgentState(state="idle"))

    def _on_chat(self, msg: ChatMessage) -> None:
        self._inbox.put(("chat", msg.text))

    def _on_transcript(self, msg: Transcript) -> None:
        self._inbox.put(("voice", msg.text))   # STT seam = same inbox

    def _on_health(self, msg: Any) -> None:
        self.node_health[msg.node] = {
            "state": msg.state, **(msg.details or {}),
        }

    # ── the loop (one turn per inbox item, off the bus thread) ───

    def tick(self) -> None:
        try:
            source, text = self._inbox.get(timeout=self._tick_interval_s)
        except queue.Empty:
            return
        self.turns += 1
        self.bus.publish(AgentState(state="thinking"))
        time.sleep(self.thinking_delay_s)    # the fake model latency
        try:
            reply = self._respond(text)
        except Exception as exc:  # noqa: BLE001 — a bad turn never kills tier 1
            reply = f"(turn failed: {type(exc).__name__}: {exc})"
            self.bus.publish(AgentState(state="error"))
        self.memory.append(source, text, reply)
        self.bus.publish(ChatReply(text=reply))
        self.bus.publish(Speech(text=reply))    # the TTS seam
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

    def teardown(self) -> None:
        self.bus.publish(AgentState(state="idle"))
        self.memory.flush()

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["turns"] = self.turns
        base["memory_entries"] = self.memory.count()
        base["persona"] = self.persona
        return base


def make_node(bus: Any, config: dict[str, Any]) -> AgentNode:
    return AgentNode(bus=bus, **config)
