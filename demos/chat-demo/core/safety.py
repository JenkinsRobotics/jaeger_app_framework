"""Safety gates for agent actions."""

from __future__ import annotations

import re

_FORGET = re.compile(r"\bforget\s+everything\b", re.I)
_FORCE = re.compile(r"\bforce\b", re.I)


def check_command(text: str) -> str | None:
    if _FORGET.search(text) and not _FORCE.search(text):
        return (
            "That clears memory. Say 'forget everything force' if you "
            "really want that."
        )
    return None
