"""Prompt/persona assembly — STAND-IN.

Real JROS: ``jaeger_os/agent/prompts/`` (assemble.py, context_blocks,
rules, reflection — the system-prompt pipeline) +
``jaeger_os/agent/personas/lilith/``. Here it's one function that
answers when no tool matched — the slot where the LLM call goes.
"""

from __future__ import annotations

from typing import Any

from ..personas.lilith_demo import GREETINGS, SIGNATURE


def persona_reply(persona: str, text: str, tools: list[Any]) -> str:
    lowered = text.lower().strip()
    if any(g in lowered for g in GREETINGS):
        return (f"Hey! {SIGNATURE} Try a command — "
                + ", ".join(f"“{t.description.split(':')[-1].strip()}”"
                            for t in tools[:3]) + " …")
    catalog = "\n".join(f"  • {t.name} — {t.description}" for t in tools)
    return (f"({persona}) I heard “{text}” but no tool matched. "
            f"I can do:\n{catalog}")
