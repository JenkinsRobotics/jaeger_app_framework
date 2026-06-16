"""The animation node — Mochi's heart, on the format.

Real Mochi: ``nodes/animation/node.py`` (``AnimationNode(MochiNodeBase)``,
spawned as a subprocess by ``main.py``, publishing frames through the
XPUB/XSUB broker at an fps target). Here: the same thing on
``FrameNode`` — the chassis class that formats MochiNodeBase's
``_update_tick`` / ``_render_tick`` split — running as a SUBPROCESS
with built-in modes and a MochiScript-mini player.

Modes: rainbow, scanner (the KITT bar), pulse, sparkle, off.
Script: ``scripts/<name>.mscript`` — lines of ``mode <name>``,
``wait <seconds>``, ``loop``.
"""

from __future__ import annotations

import colorsys
import math
import os
import pathlib
import random
import time
from typing import Any

from app.node import FrameNode
from core.messages import (
    DisplayConfig,
    EmotionCommand,
    Frame,
    ModeCommand,
    ScriptCommand,
)

_SCRIPTS_DIR = pathlib.Path(__file__).parent.parent.parent / "scripts"


def _rgb(r: float, g: float, b: float, brightness: float) -> int:
    return ((int(max(0.0, min(1.0, r * brightness)) * 255) << 16)
            | (int(max(0.0, min(1.0, g * brightness)) * 255) << 8)
            | int(max(0.0, min(1.0, b * brightness)) * 255))


def _hex_rgb(color: str) -> tuple[float, float, float]:
    c = color.lstrip("#")
    return (int(c[0:2], 16) / 255, int(c[2:4], 16) / 255,
            int(c[4:6], 16) / 255)


class AnimationNode(FrameNode):
    def __init__(self, *, bus: Any, fps: float = 12.0, width: int = 32,
                 height: int = 16, brightness: float = 1.0,
                 **_: Any) -> None:
        super().__init__(bus=bus, fps=fps, name="animation")
        self.width, self.height = int(width), int(height)
        self.brightness = float(brightness)
        self.mode = "rainbow"
        self.pulse_color = "#1e88e5"
        self._seq = 0
        self._t0 = time.monotonic()
        # MochiScript-mini state.
        self._script_name = ""
        self._script: list[tuple[str, str]] = []
        self._script_ip = 0
        self._script_wait_until = 0.0

    # ── wiring ───────────────────────────────────────────────────

    def setup(self) -> None:
        self.bus.subscribe("/act/mode", self._on_mode)
        self.bus.subscribe("/act/script", self._on_script)
        self.bus.subscribe("/act/display", self._on_display)
        self.bus.subscribe("/act/emotion", self._on_emotion)

    def _on_mode(self, msg: ModeCommand) -> None:
        self.mode = msg.mode
        self.pulse_color = msg.color
        self._script_name = ""          # manual mode stops the script

    def _on_display(self, msg: DisplayConfig) -> None:
        self.brightness = max(0.0, min(1.0, float(msg.brightness)))

    def _on_emotion(self, msg: EmotionCommand) -> None:
        self._script_name = ""
        self.brightness = max(0.0, min(1.0, float(msg.intensity)))
        if msg.emotion == "happy":
            self.mode = "sparkle"
            self.pulse_color = "#ffd54f"
        elif msg.emotion == "sad":
            self.mode = "pulse"
            self.pulse_color = "#42a5f5"
        elif msg.emotion == "angry":
            self.mode = "scanner"
            self.pulse_color = "#e53935"
        elif msg.emotion == "curious":
            self.mode = "rainbow"
            self.pulse_color = "#ab47bc"
        elif msg.emotion == "off":
            self.mode = "off"
        else:
            self.mode = "pulse"
            self.pulse_color = "#66bb6a"

    def _on_script(self, msg: ScriptCommand) -> None:
        if msg.action == "stop":
            self._script_name = ""
            return
        path = _SCRIPTS_DIR / f"{msg.name}.mscript"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            self.mode = "off"
            return
        program: list[tuple[str, str]] = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            verb, _, arg = line.partition(" ")
            program.append((verb.lower(), arg.strip()))
        self._script_name = msg.name
        self._script = program
        self._script_ip = 0
        self._script_wait_until = 0.0

    # ── FrameNode hooks ──────────────────────────────────────────

    def update_tick(self, ts: float) -> None:
        """Advance the MochiScript-mini interpreter."""
        if not self._script_name or ts < self._script_wait_until:
            return
        steps = 0
        while steps < len(self._script) + 1:
            steps += 1
            if self._script_ip >= len(self._script):
                self._script_name = ""    # script ended (no loop)
                return
            verb, arg = self._script[self._script_ip]
            self._script_ip += 1
            if verb == "mode":
                self.mode = arg or "off"
            elif verb == "wait":
                try:
                    self._script_wait_until = ts + float(arg)
                except ValueError:
                    self._script_wait_until = ts + 1.0
                return
            elif verb == "loop":
                self._script_ip = 0

    def render_tick(self, ts: float) -> None:
        t = ts - self._t0
        w, h, b = self.width, self.height, self.brightness
        pixels = [0] * (w * h)
        if self.mode == "rainbow":
            for x in range(w):
                hue = (x / w + t * 0.15) % 1.0
                col = _rgb(*colorsys.hsv_to_rgb(hue, 1.0, 1.0), b)
                for y in range(h):
                    pixels[y * w + x] = col
        elif self.mode == "scanner":
            pos = (math.sin(t * 2.0) * 0.5 + 0.5) * (w - 1)
            for x in range(w):
                glow = max(0.0, 1.0 - abs(x - pos) / 4.0) ** 2
                col = _rgb(glow, 0.0, 0.0, b)
                for y in range(h):
                    pixels[y * w + x] = col
        elif self.mode == "pulse":
            level = (math.sin(t * 3.0) * 0.5 + 0.5)
            r, g, bl = _hex_rgb(self.pulse_color)
            col = _rgb(r * level, g * level, bl * level, b)
            pixels = [col] * (w * h)
        elif self.mode == "sparkle":
            for i in random.sample(range(w * h), k=max(1, w * h // 12)):
                pixels[i] = _rgb(1.0, 1.0, 1.0, b * random.random())
        self._seq += 1
        self.bus.publish(Frame(pixels=pixels, width=w, height=h,
                               seq=self._seq, mode=self.mode))

    def teardown(self) -> None:
        # Blank on shutdown — Mochi's renderer leaves no ghost frame.
        self.bus.publish(Frame(pixels=[0] * (self.width * self.height),
                               width=self.width, height=self.height,
                               seq=self._seq + 1, mode="off"))

    def health(self) -> dict[str, Any]:
        base = super().health()
        base["mode"] = self.mode
        base["script"] = self._script_name or None
        base["brightness"] = self.brightness
        base["pid"] = os.getpid()
        return base


if __name__ == "__main__":
    from app.child import child_main
    from core.messages import MESSAGES
    child_main(lambda bus, config: AnimationNode(bus=bus, **config),
               registry=MESSAGES)
