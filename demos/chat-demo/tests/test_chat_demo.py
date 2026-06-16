"""Headless chat-demo behavior."""

from __future__ import annotations

import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from app import JaegerApp  # noqa: E402
from core.messages import ChatMessage, ChatReply, MESSAGES  # noqa: E402

DEMO = pathlib.Path(__file__).parent.parent


def _wait_for(cond, timeout_s=5.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.05)
    return cond()


def test_agent_tools_safety_and_adapter_selection():
    app = JaegerApp(DEMO, registry=MESSAGES)
    app.spec.event_loop = "none"
    app.boot()
    replies: list[ChatReply] = []
    try:
        app.bus.subscribe("/sense/chat_reply", replies.append)
        # The agent is the Tier-1 CORE (not a supervised node).
        assert app.core is not None
        time.sleep(0.5)   # let the zmq pub/sub subscriptions propagate

        app.bus.publish(ChatMessage(text="remember tea at five"))
        assert _wait_for(lambda: replies and "Remembered" in replies[-1].text)

        app.bus.publish(ChatMessage(text="recall"))
        assert _wait_for(lambda: "tea at five" in replies[-1].text)

        app.bus.publish(ChatMessage(text="forget everything"))
        assert _wait_for(lambda: "clears memory" in replies[-1].text)

        app.bus.publish(ChatMessage(text="forget everything force"))
        assert _wait_for(lambda: "Memory cleared" in replies[-1].text)

        app.bus.publish(ChatMessage(text="use adapter openai"))
        assert _wait_for(lambda: replies[-1].adapter == "openai")

        app.bus.publish(ChatMessage(text="hello"))
        assert _wait_for(lambda: replies[-1].adapter == "openai"
                         and "openai adapter placeholder" in replies[-1].text)
    finally:
        app.shutdown()

    registry = DEMO / ".run" / "chat-demo.children.json"
    assert (not registry.exists() or registry.read_text() in ("", "{}"))
