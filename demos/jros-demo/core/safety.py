"""Safety — a working mini of ``jaeger_os/core/safety/permissions.py``
(the 6-tier permission system: READ_ONLY → DEV_BYPASS, confirmation
providers, one-way safe modes).

The demo keeps ONE rule so the seam is visible: fault injection
(``crash motor``) is a destructive command and needs explicit intent
— append ``force``. The agent consults this BEFORE tool dispatch,
exactly where the real tier check sits."""

from __future__ import annotations

import re

_CRASH = re.compile(r"\bcrash\s+(?:the\s+)?motor\b", re.I)
_FORCE = re.compile(r"\bforce\b", re.I)


def check_command(text: str) -> str | None:
    """Return a refusal string, or None to allow. (Real JROS: raises
    PermissionDenied / routes to a confirmation provider per tier.)"""
    if _CRASH.search(text) and not _FORCE.search(text):
        return ("That's fault injection on a hardware node — say "
                "“crash motor force” if you mean it. "
                "(core/safety standing in for the real permission tiers.)")
    return None
