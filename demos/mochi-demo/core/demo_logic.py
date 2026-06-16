"""Toolkit-neutral Mochi demo behavior.

Surfaces may be PySide today and Swift tomorrow. Keep Library choices,
message construction, and plain-text formatting here so the GUI remains a
replaceable shell.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.messages import DisplayConfig, ModeCommand, ScriptCommand

MODES: tuple[str, ...] = ("rainbow", "scanner", "pulse", "sparkle", "off")


def available_modes() -> tuple[str, ...]:
    return MODES


def script_names(scripts_dir: Path) -> list[str]:
    return [path.stem for path in sorted(scripts_dir.glob("*.mscript"))]


def mode_command(mode: str) -> ModeCommand:
    if mode not in MODES:
        raise ValueError(f"unknown mode: {mode}")
    return ModeCommand(mode=mode)


def run_script_command(name: str) -> ScriptCommand:
    return ScriptCommand(action="run", name=name)


def stop_script_command() -> ScriptCommand:
    return ScriptCommand(action="stop")


def brightness_config(value: int) -> DisplayConfig:
    value = max(0, min(100, value))
    return DisplayConfig(brightness=value / 100.0)


def node_table_cells(row: dict[str, Any]) -> tuple[str, ...]:
    age = row["health_age_s"]
    return (
        row["id"],
        str(row["tier"]),
        row["backend"],
        row["state"],
        f"{row['uptime_s']:.0f}s",
        str(row["restarts"]),
        "-" if age is None else f"{age:.1f}s",
    )


def frame_status_text(msg: Any) -> str:
    return f"mode: {msg.mode} · frame {msg.seq}"


def log_line_text(msg: Any) -> str:
    return f"[{msg.level}] [{msg.source}] {msg.line}"
