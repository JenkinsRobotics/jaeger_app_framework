"""Demo app, headless: boots the REAL manifest (qt surfaces excluded
— boot() doesn't start surfaces), drives the actual nodes over the
actual ZMQ bus, crashes the motor subprocess, and watches the
supervisor bring it back. The GUI itself is the operator's walk.

Run from demo/:  ../.venv/bin/python -m pytest tests/ -q
"""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from app import JaegerApp  # noqa: E402
from app import supervisor as supervisor_mod  # noqa: E402
from core.messages import MESSAGES, LedCommand, MotorCommand  # noqa: E402

DEMO = pathlib.Path(__file__).parent.parent


def _wait_for(cond, timeout_s=10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.05)
    return cond()


def test_demo_boot_telemetry_crash_restart_shutdown(monkeypatch):
    monkeypatch.setattr(supervisor_mod, "_BACKOFF_BASE_S", 0.2)
    app = JaegerApp(DEMO, registry=MESSAGES)
    app.spec.event_loop = "none"          # core only, no Qt
    app.boot()
    try:
        # All three nodes up.
        assert _wait_for(lambda: all(
            r["state"] == "running" for r in app.supervisor.ls()))

        # Telemetry flows: pulse (thread node) + motor (subprocess).
        pulses, motors, leds = [], [], []
        app.bus.subscribe("/sense/pulse", pulses.append)
        app.bus.subscribe("/sense/motor", motors.append)
        app.bus.subscribe("/sense/led", leds.append)
        assert _wait_for(lambda: pulses and motors)
        first_pid = motors[-1].pid

        # Actuation: LED command lands in the ledsim node.
        app.bus.publish(LedCommand(color="#e53935", pattern="solid"))
        assert _wait_for(
            lambda: leds and leds[-1].color == "#e53935")

        # Motor jog runs, then auto-neutralizes (the firmware clamp).
        app.bus.publish(MotorCommand(cmd="jog", speed=60))
        assert _wait_for(
            lambda: motors and motors[-1].moving, timeout_s=5.0)
        assert _wait_for(
            lambda: motors and not motors[-1].moving, timeout_s=6.0)

        # 💥 Crash the subprocess; on_failure brings back a NEW pid.
        handle = app.supervisor._get("motor")
        app.bus.publish(MotorCommand(cmd="crash"))
        assert _wait_for(lambda: handle.restarts >= 1, timeout_s=15.0), \
            "supervisor never restarted the crashed motor node"
        motors.clear()
        assert _wait_for(lambda: motors, timeout_s=10.0), \
            "restarted motor never resumed telemetry"
        assert motors[-1].pid != first_pid
        diag = app.supervisor.diagnose("motor")
        assert diag["restarts"] >= 1 and diag["crash_loop"] is False
    finally:
        app.shutdown()

    # No orphans: the children registry is empty after shutdown.
    registry = DEMO / ".run" / "app-demo.children.json"
    assert (not registry.exists()
            or registry.read_text() in ("", "{}"))
    # Slot released — a fresh boot succeeds immediately.
    app2 = JaegerApp(DEMO, registry=MESSAGES)
    app2.spec.event_loop = "none"
    app2.boot()
    app2.shutdown()
