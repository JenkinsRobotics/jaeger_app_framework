"""JROS demo, headless: the whole pipeline — chat/voice → tier-1
agent → tools → bus → nodes → sim hardware — plus the safety gate,
memory, and the supervised crash/restart of the motor subprocess
TRIGGERED THROUGH THE AGENT (“crash motor force”).

Run from demos/jros-demo/:  ../../.venv/bin/python -m pytest tests/ -q
"""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from app import JaegerApp  # noqa: E402
from app import supervisor as supervisor_mod  # noqa: E402
from core.messages import MESSAGES, ChatMessage, Transcript  # noqa: E402

DEMO = pathlib.Path(__file__).parent.parent


def _wait_for(cond, timeout_s=10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.05)
    return cond()


def test_agent_pipeline_safety_memory_and_crash_restart(monkeypatch, tmp_path):
    monkeypatch.setattr(supervisor_mod, "_BACKOFF_BASE_S", 0.2)
    app = JaegerApp(DEMO, registry=MESSAGES)
    app.spec.event_loop = "none"
    # Fast turns + isolated memory for the test run.
    app.config.setdefault("agent", {})["thinking_delay_s"] = 0.05
    app.boot()
    # Point the booted agent's memory at a temp file (state-of-record
    # stays in the tier-1 core — we just don't pollute the demo's .run/).
    agent = app.core
    from core.memory import Memory
    agent.memory = Memory(tmp_path / "memory.jsonl")
    try:
        replies, leds, motors, speech, states = [], [], [], [], []
        app.bus.subscribe("/sense/chat", lambda m: replies.append(m.text))
        app.bus.subscribe("/sense/led", leds.append)
        app.bus.subscribe("/sense/motor", motors.append)
        app.bus.subscribe("/act/speech", speech.append)
        app.bus.subscribe("/sense/agent_state",
                          lambda m: states.append(m.state))

        # The Tier-1 core booted; the tier-3 nodes are all up. The core is
        # NOT a supervised node — identity isn't respawnable.
        assert app.core is not None
        assert "agent" not in {r["id"] for r in app.supervisor.ls()}
        assert _wait_for(lambda: all(
            r["state"] == "running" for r in app.supervisor.ls()))

        # Chat → tool → bus → led node.
        app.bus.publish(ChatMessage(text="led red"))
        assert _wait_for(lambda: replies and "LED set to red" in replies[-1])
        assert _wait_for(lambda: leds and leds[-1].color == "#e53935")
        assert "thinking" in states          # the avatar saw it think

        # The STT seam: a transcript is just another turn.
        app.bus.publish(Transcript(text="jog 30"))
        assert _wait_for(lambda: any("Jogging" in r for r in replies))
        assert _wait_for(lambda: motors and motors[-1].moving, timeout_s=6.0)
        # …and the reply also went out the TTS seam.
        assert any("Jogging" in s.text for s in speech)

        # Safety gate: crash without 'force' is refused; nothing dies.
        before = app.supervisor.diagnose("motor")["restarts"]
        app.bus.publish(ChatMessage(text="crash motor"))
        assert _wait_for(lambda: any("force" in r for r in replies))
        time.sleep(0.5)
        assert app.supervisor.diagnose("motor")["restarts"] == before

        # With force: the subprocess dies and the supervisor restarts it.
        first_pid = motors[-1].pid
        app.bus.publish(ChatMessage(text="crash motor force"))
        handle = app.supervisor._get("motor")
        assert _wait_for(lambda: handle.restarts > before, timeout_s=15.0)
        motors.clear()
        assert _wait_for(lambda: motors, timeout_s=10.0)
        assert motors[-1].pid != first_pid

        # Memory: remember → recall, persisted.
        app.bus.publish(ChatMessage(text="remember tea at five"))
        assert _wait_for(lambda: any("Remembered" in r for r in replies))
        app.bus.publish(ChatMessage(text="recall"))
        assert _wait_for(lambda: any("tea at five" in r for r in replies))
        assert (tmp_path / "memory.jsonl").exists()
    finally:
        app.shutdown()

    registry = DEMO / ".run" / "jros-demo.children.json"
    assert (not registry.exists() or registry.read_text() in ("", "{}"))
