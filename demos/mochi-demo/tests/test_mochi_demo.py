"""Mochi demo, headless: frames from the subprocess renderer over the
broker, mode switching, the MochiScript-mini player, brightness,
the baseline agent, and a supervised renderer restart.

Run from demos/mochi-demo/:  ../../.venv/bin/python -m pytest tests/ -q
"""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from app import JaegerApp  # noqa: E402
from core.messages import (  # noqa: E402
    MESSAGES,
    ChatMessage,
    ChatReply,
    DisplayConfig,
    ModeCommand,
    ScriptCommand,
)

DEMO = pathlib.Path(__file__).parent.parent


def _wait_for(cond, timeout_s=10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.05)
    return cond()


def test_frames_modes_script_brightness_disable_and_restart():
    app = JaegerApp(DEMO, registry=MESSAGES)
    app.spec.event_loop = "none"
    app.boot()
    try:
        frames: list = []
        replies: list[ChatReply] = []
        app.bus.subscribe("/sense/frame", frames.append)
        app.bus.subscribe("/sense/chat_reply", replies.append)

        # The subprocess renderer streams frames over the broker.
        assert _wait_for(lambda: len(frames) >= 5, timeout_s=10.0)
        f = frames[-1]
        assert (f.width, f.height) == (32, 16)
        assert len(f.pixels) == 32 * 16
        assert f.mode == "rainbow"          # boot default
        assert any(p for p in f.pixels)     # actually lit

        # Library: switch mode.
        app.bus.publish(ModeCommand(mode="scanner"))
        assert _wait_for(lambda: frames and frames[-1].mode == "scanner")

        # MochiScript mini: run → first line takes over; stop → stays.
        app.bus.publish(ScriptCommand(action="run", name="demo"))
        assert _wait_for(lambda: frames and frames[-1].mode == "rainbow")
        app.bus.publish(ScriptCommand(action="stop"))

        # Settings: brightness to ~0 → frame goes dark.
        app.bus.publish(ModeCommand(mode="pulse"))
        app.bus.publish(DisplayConfig(brightness=0.0))
        assert _wait_for(
            lambda: frames and frames[-1].mode == "pulse"
            and not any(frames[-1].pixels), timeout_s=8.0)
        app.bus.publish(DisplayConfig(brightness=1.0))

        # Baseline agent: it's the Tier-1 CORE (not a supervised node).
        assert app.core is not None
        app.bus.publish(ChatMessage(text="I am sad today"))
        assert _wait_for(lambda: replies and replies[-1].emotion == "sad")
        assert _wait_for(lambda: frames and frames[-1].mode == "pulse")
        app.bus.publish(ChatMessage(text="happy"))
        assert _wait_for(lambda: replies and replies[-1].emotion == "happy")
        assert _wait_for(lambda: frames and frames[-1].mode == "sparkle")

        # Supervised renderer restart: new process, frames resume.
        first_pid = app.supervisor.diagnose("animation")["health"].get("pid")
        app.supervisor.restart("animation")
        frames.clear()
        assert _wait_for(lambda: len(frames) >= 3, timeout_s=10.0)
        assert _wait_for(
            lambda: app.supervisor.diagnose("animation")["health"]
            .get("pid") not in (None, first_pid), timeout_s=10.0)
        assert app.supervisor.diagnose("animation")["restarts"] == 1
    finally:
        app.shutdown()

    registry = DEMO / ".run" / "mochi-demo.children.json"
    assert (not registry.exists() or registry.read_text() in ("", "{}"))
