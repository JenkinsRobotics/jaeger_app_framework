"""Agentic tools for the chat demo."""

from __future__ import annotations

import dataclasses
import re
from typing import Any, Callable


@dataclasses.dataclass
class Tool:
    name: str
    description: str
    pattern: re.Pattern
    fn: Callable[[dict[str, str]], str]


def build_tools(agent: Any) -> list[Tool]:
    def remember(args: dict[str, str]) -> str:
        note = args["note"].strip()
        agent.memory.remember(note)
        return f"Remembered: {note}"

    def recall(args: dict[str, str]) -> str:  # noqa: ARG001
        notes = agent.memory.recall()
        if not notes:
            return "Nothing remembered yet."
        return "I remember:\n" + "\n".join(f"- {n}" for n in notes)

    def forget(args: dict[str, str]) -> str:  # noqa: ARG001
        agent.memory.clear()
        return "Memory cleared."

    def status(args: dict[str, str]) -> str:  # noqa: ARG001
        return (
            f"Agent online. Adapter={agent.adapters.active}; "
            f"turns={agent.turns}; memories={agent.memory.count()}."
        )

    def adapter_status(args: dict[str, str]) -> str:  # noqa: ARG001
        return (
            f"Active adapter: {agent.adapters.active}. "
            f"Available: {', '.join(agent.adapters.names())}."
        )

    def use_adapter(args: dict[str, str]) -> str:
        name = args["name"].lower()
        if not agent.adapters.use(name):
            return (
                f"Unknown adapter '{name}'. Available: "
                f"{', '.join(agent.adapters.names())}."
            )
        return f"Using adapter: {name}."

    return [
        Tool("memory.remember", "remember <note>",
             re.compile(r"\bremember\s+(?P<note>.+)$", re.I), remember),
        Tool("memory.recall", "recall",
             re.compile(r"\brecall\b", re.I), recall),
        Tool("memory.forget", "forget everything force",
             re.compile(r"\bforget\s+everything\b", re.I), forget),
        Tool("agent.status", "status",
             re.compile(r"\bstatus\b", re.I), status),
        Tool("adapter.status", "adapter",
             re.compile(r"^\s*adapter\s*$", re.I), adapter_status),
        Tool("adapter.use", "use adapter mock|openai",
             re.compile(r"\buse\s+adapter\s+(?P<name>\w+)\b", re.I),
             use_adapter),
    ]


def match_tool(tools: list[Tool],
               text: str) -> tuple[Tool | None, dict[str, str]]:
    for tool in tools:
        match = tool.pattern.search(text)
        if match:
            return tool, match.groupdict()
    return None, {}
