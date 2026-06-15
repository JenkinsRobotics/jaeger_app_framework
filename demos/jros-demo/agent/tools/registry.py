"""The tool registry — agent capabilities, the JROS pattern.

Real JROS: ``jaeger_os/agent/schemas/tool_registry.py`` (Pydantic-
validated ToolDefs, beta gating, side-effect classes, permission
tiers) + ``jaeger_os/agent/tools/`` (31 modules). Here: the same
shape, minimum viable — a tool is a name, a description, a matcher,
and a handler that acts by PUBLISHING on the bus. Nodes do the work;
tools never touch hardware directly. That separation IS the
demonstration.
"""

from __future__ import annotations

import dataclasses
import re
from typing import Any, Callable

from core.messages import LedCommand, MotorCommand

_COLORS = {"red": "#e53935", "green": "#43a047", "blue": "#1e88e5",
           "white": "#fafafa", "off": "#202020"}


@dataclasses.dataclass
class Tool:
    name: str
    description: str
    pattern: re.Pattern
    fn: Callable[[dict[str, str]], str]


def build_tools(agent: Any) -> list[Tool]:
    """Tools close over the agent for its bus + health cache —
    the same way real JROS tools reach the runtime through main.py."""
    bus = agent.bus

    def led(args: dict[str, str]) -> str:
        color = args["color"].lower()
        if color == "off":
            bus.publish(LedCommand(pattern="off"))
            return "LED off."
        bus.publish(LedCommand(color=_COLORS[color], pattern="solid"))
        return f"LED set to {color}."

    def jog(args: dict[str, str]) -> str:
        speed = max(-100, min(100, int(args["speed"])))
        bus.publish(MotorCommand(cmd="jog", speed=speed))
        return (f"Jogging the motor at {speed} — it auto-stops in 2 s "
                "(the firmware clamp).")

    def stop(args: dict[str, str]) -> str:  # noqa: ARG001
        bus.publish(MotorCommand(cmd="stop"))
        return "Motor stopped."

    def crash(args: dict[str, str]) -> str:  # noqa: ARG001
        bus.publish(MotorCommand(cmd="crash"))
        return ("Crashing the motor node 💥 — watch the supervisor "
                "bring it back with a new pid.")

    def status(args: dict[str, str]) -> str:  # noqa: ARG001
        if not agent.node_health:
            return "No node heartbeats cached yet — ask me again in a second."
        lines = ["Node status (from /sys/node_health):"]
        for node, h in sorted(agent.node_health.items()):
            extra = ", ".join(
                f"{k}={v}" for k, v in h.items()
                if k not in ("state", "name", "error", "uptime_s")
            )
            lines.append(f"  • {node}: {h.get('state')}"
                         + (f"  ({extra})" if extra else ""))
        return "\n".join(lines)

    def remember(args: dict[str, str]) -> str:
        agent.memory.remember(args["note"])
        return f"Remembered: “{args['note']}”"

    def recall(args: dict[str, str]) -> str:  # noqa: ARG001
        notes = agent.memory.recall()
        if not notes:
            return "Nothing remembered yet — try: remember <something>."
        return "I remember:\n" + "\n".join(f"  • {n}" for n in notes)

    return [
        Tool("led", "set the LED: led red|green|blue|white|off",
             re.compile(r"\bled\s+(?P<color>red|green|blue|white|off)\b", re.I),
             led),
        Tool("motor.jog", "run the motor: jog <-100..100>",
             re.compile(r"\b(?:jog|motor)\s+(?P<speed>-?\d+)\b", re.I), jog),
        Tool("motor.stop", "stop the motor: stop",
             re.compile(r"^\s*stop\b", re.I), stop),
        Tool("motor.crash", "fault-inject the motor node: crash motor",
             re.compile(r"\bcrash\s+(?:the\s+)?motor\b", re.I), crash),
        Tool("node.status", "node health: status",
             re.compile(r"\bstatus\b", re.I), status),
        Tool("memory.remember", "store a note: remember <note>",
             re.compile(r"\bremember\s+(?P<note>.+)$", re.I), remember),
        Tool("memory.recall", "list notes: recall",
             re.compile(r"\brecall\b", re.I), recall),
    ]


def match_tool(tools: list[Tool],
               text: str) -> tuple[Tool | None, dict[str, str]]:
    for tool in tools:
        m = tool.pattern.search(text)
        if m:
            return tool, m.groupdict()
    return None, {}
