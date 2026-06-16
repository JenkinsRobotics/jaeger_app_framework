"""Mochi agent tools.

Tools publish typed intents onto the bus. The animation node renders them;
the GUI only observes.
"""

from __future__ import annotations

import dataclasses
import re
from typing import Any, Callable


@dataclasses.dataclass
class Tool:
    name: str
    description: str
    pattern: re.Pattern
    fn: Callable[[dict[str, str]], tuple[str, str]]


def build_tools(agent: Any) -> list[Tool]:
    def mood(args: dict[str, str]) -> tuple[str, str]:
        emotion = args["emotion"].lower()
        return f"Mochi face set to {emotion}.", emotion

    return [
        Tool(
            "mood",
            "mood happy|sad|angry|curious|calm|off",
            re.compile(
                r"\b(?P<emotion>happy|sad|angry|curious|calm|off)\b",
                re.I,
            ),
            mood,
        ),
    ]


def match_tool(tools: list[Tool],
               text: str) -> tuple[Tool | None, dict[str, str]]:
    for tool in tools:
        m = tool.pattern.search(text)
        if m:
            return tool, m.groupdict()
    return None, {}
