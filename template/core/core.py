"""core.py — your app's Tier-1 CORE (the host/core role, spec § Core).

A Core is the heavy, identity-critical, in-process thing your app is built
around — typically a local model / agent brain. Unlike a node it:

  - initializes on the OS MAIN thread (the chassis builds it there, after the
    bus and BEFORE nodes/surfaces — ``Core.__init__`` asserts the main thread,
    which is exactly what a GPU/Metal model backend needs);
  - is identity-critical — NOT supervised, NO restart (if it dies, the app is
    down);
  - talks over the bus like everything else (surfaces reach it via the bus).

This example loads nothing — it just echoes ``/act/command`` to
``/sense/result`` on its OWN worker thread. Replace the body with your real
core: load your model in ``__init__`` (on the main thread), run it on the
worker, publish results. Delete this file AND the ``[core]`` entry in
jaeger.toml if your app has no main-thread core.
"""

from __future__ import annotations

import queue
import threading
from typing import Any

from app.core import Core
from core.messages import Command, Result


class AppCore(Core):
    def __init__(self, *, bus: Any, **_: Any) -> None:
        super().__init__(bus=bus)            # asserts the OS main thread
        # Heavy main-thread init goes here (e.g. load a model / GPU backend).
        self._inbox: "queue.Queue[str]" = queue.Queue()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def setup(self) -> None:
        self.bus.subscribe("/act/command", self._on_command)
        self._thread = threading.Thread(
            target=self._loop, name="app-core", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _on_command(self, msg: Command) -> None:
        self._inbox.put(msg.text)            # queue OFF the bus delivery thread

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                text = self._inbox.get(timeout=0.05)
            except queue.Empty:
                continue
            # Your real work goes here — model generation, etc. — on THIS
            # worker thread, never the main thread, so the GUI never blocks.
            self.bus.publish(Result(text=f"echo: {text}"))


def make_core(bus: Any, config: dict[str, Any]) -> AppCore:
    return AppCore(bus=bus, **config)
