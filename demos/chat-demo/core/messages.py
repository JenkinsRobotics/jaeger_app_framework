"""Typed bus messages for chat-demo."""

from __future__ import annotations

from dataclasses import dataclass

from app.bus.api import MessageRegistry
from app.health import NodeHealth
from app.logging import LogLine


@dataclass
class ChatMessage:
    text: str = ""
    source: str = "gui"
    topic: str = "/act/chat"


@dataclass
class ChatReply:
    text: str = ""
    adapter: str = "mock"
    topic: str = "/sense/chat_reply"


@dataclass
class AgentState:
    state: str = "idle"
    adapter: str = "mock"
    topic: str = "/sense/agent_state"


MESSAGES = MessageRegistry()
MESSAGES.register_all([ChatMessage, ChatReply, AgentState, NodeHealth, LogLine])

__all__ = ["MESSAGES", "ChatMessage", "ChatReply", "AgentState"]
