"""Prompt/persona assembly slot for Mochi.

The demo response is rule-based. A production LLM path should replace this
function's internals while keeping the same reply + emotion contract.
"""

from __future__ import annotations

from typing import Any

from ..personas.mochi_demo import GREETINGS, SIGNATURE


def infer_emotion(text: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ("sad", "lonely", "upset", "cry")):
        return "sad"
    if any(word in lowered for word in ("happy", "great", "yay", "love")):
        return "happy"
    if any(word in lowered for word in ("angry", "mad", "annoyed")):
        return "angry"
    if any(word in lowered for word in ("curious", "wonder", "why", "?")):
        return "curious"
    return "calm"


def persona_reply(persona: str, text: str,
                  tools: list[Any]) -> tuple[str, str]:
    emotion = infer_emotion(text)
    lowered = text.lower().strip()
    if any(g in lowered for g in GREETINGS):
        return (
            f"Hey. {SIGNATURE} Try 'happy', 'sad', 'curious', or 'calm'.",
            "happy",
        )
    catalog = ", ".join(t.description for t in tools)
    return (
        f"({persona}) I heard '{text}'. I feel {emotion}. "
        f"You can also ask for: {catalog}.",
        emotion,
    )
