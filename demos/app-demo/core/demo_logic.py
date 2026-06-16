"""Toolkit-neutral app-demo behavior.

The PySide surface owns widgets and rendering. This module owns reusable
demo decisions: which messages controls emit and how chassis rows/logs are
presented as plain strings.
"""

from __future__ import annotations

from typing import Any

from core.messages import LedCommand, MotorCommand, MotorState


def led_command(color: str, pattern: str = "solid") -> LedCommand:
    return LedCommand(color=color, pattern=pattern)


def led_off_command() -> LedCommand:
    return LedCommand(pattern="off")


def motor_jog_command(speed: int) -> MotorCommand:
    return MotorCommand(cmd="jog", speed=speed)


def motor_stop_command() -> MotorCommand:
    return MotorCommand(cmd="stop")


def motor_crash_command() -> MotorCommand:
    return MotorCommand(cmd="crash")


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


def monitor_pulse_text(value: float) -> str:
    return f"pulse: {value:.2f}"


def monitor_motor_text(msg: MotorState) -> str:
    return f"motor: {msg.speed:+d} (pid {msg.pid})"


def motor_state_text(msg: MotorState) -> str:
    state = (
        f"RUNNING ({msg.runtime_left_s:.1f}s left)"
        if msg.moving
        else "idle"
    )
    return f"Motor: speed {msg.speed:+d}  {state}   pid {msg.pid}"


def log_line_text(msg: Any) -> str:
    return f"[{msg.level}] [{msg.source}] {msg.line}"
