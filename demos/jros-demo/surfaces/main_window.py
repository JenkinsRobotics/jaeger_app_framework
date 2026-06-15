"""The JROS-demo shell — what the TUI + avatar widget + tray become
in the format (real JROS: ``jaeger_os/interfaces/{tui,rich_tui,tray}``
→ surfaces of ONE shell process).

Left: Lilith-demo — avatar face (animation node), chat (the agent),
🎤 simulate-voice (the STT seam). Right: the supervisor (nodes table,
verbs), telemetry (LED, motor), the /sys/log stream.
"""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.surfaces import make_bus_bridge
from core.messages import ChatMessage, Transcript

_COLUMNS = ("id", "tier", "backend", "state", "uptime", "restarts",
            "health age")


class MainWindow(QMainWindow):
    def __init__(self, ctx: Any) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle(
            "JROS Demo — the JROS shape on the Jaeger app format")
        self.resize(1180, 680)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        # ── left: the agent (tier 1) ─────────────────────────────
        left = QVBoxLayout()

        avatar_box = QGroupBox("Avatar (animation node ← agent state)")
        ab = QVBoxLayout()
        self.avatar = QLabel("🙂")
        self.avatar.setAlignment(Qt.AlignCenter)
        self.avatar.setFont(QFont("Apple Color Emoji", 64))
        self.caption = QLabel("ready")
        self.caption.setAlignment(Qt.AlignCenter)
        ab.addWidget(self.avatar)
        ab.addWidget(self.caption)
        avatar_box.setLayout(ab)
        left.addWidget(avatar_box)

        chat_box = QGroupBox("Chat with Lilith-demo (tier-1 agent node)")
        cb = QVBoxLayout()
        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_view.setFont(QFont("Menlo", 11))
        cb.addWidget(self.chat_view)
        row = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText(
            "try: led red · jog 60 · status · remember tea at 5 · "
            "crash motor force")
        self.chat_input.returnPressed.connect(self._send_chat)
        btn_send = QPushButton("Send")
        btn_send.clicked.connect(self._send_chat)
        btn_voice = QPushButton("🎤 voice…")
        btn_voice.setToolTip(
            "Simulates the STT seam: publishes /sense/transcript, "
            "exactly what whisper does in real JROS")
        btn_voice.clicked.connect(self._simulate_voice)
        row.addWidget(self.chat_input)
        row.addWidget(btn_send)
        row.addWidget(btn_voice)
        cb.addLayout(row)
        chat_box.setLayout(cb)
        left.addWidget(chat_box, 1)
        root.addLayout(left, 3)

        # ── right: tiers 3+4 — supervisor + telemetry + log ──────
        right = QVBoxLayout()

        nodes_box = QGroupBox("Nodes (the supervisor — tiers in column 2)")
        nb = QVBoxLayout()
        self.table = QTableWidget(0, len(_COLUMNS))
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        nb.addWidget(self.table)
        verbs = QHBoxLayout()
        for label, fn in (("Start", self._verb_start),
                          ("Stop", self._verb_stop),
                          ("Restart", self._verb_restart),
                          ("Diagnose", self._verb_diagnose)):
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            verbs.addWidget(btn)
        nb.addLayout(verbs)
        nodes_box.setLayout(nb)
        right.addWidget(nodes_box, 2)

        telem_box = QGroupBox("Sim hardware")
        tb = QHBoxLayout()
        tb.addWidget(QLabel("LED:"))
        self.led_dot = QLabel()
        self.led_dot.setFixedSize(26, 26)
        self._set_led("#202020")
        tb.addWidget(self.led_dot)
        self.lbl_motor = QLabel("motor: —")
        self.lbl_motor.setFont(QFont("Menlo", 11))
        tb.addWidget(self.lbl_motor, 1)
        telem_box.setLayout(tb)
        right.addWidget(telem_box)

        log_box = QGroupBox("Log (/sys/log)")
        lb = QVBoxLayout()
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Menlo", 10))
        lb.addWidget(self.log_view)
        log_box.setLayout(lb)
        right.addWidget(log_box, 1)
        root.addLayout(right, 3)

        # ── bus → widgets ────────────────────────────────────────
        self._bridge = make_bus_bridge(ctx.bus, [
            "/sense/chat", "/sense/avatar", "/sense/led",
            "/sense/motor", "/sys/log",
        ])
        self._bridge.message.connect(self._on_msg)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_table)
        self._timer.start(500)
        self._refresh_table()
        self._append_chat(
            "system",
            "Lilith-demo online — a rule-based stand-in wearing the "
            "real JROS skeleton (agent/ → tools → bus → nodes). "
            "Say “hi”, or try the placeholder commands below.")

    # ── chat / voice ─────────────────────────────────────────────

    def _send_chat(self) -> None:
        text = self.chat_input.text().strip()
        if not text:
            return
        self.chat_input.clear()
        self._append_chat("you", text)
        self.ctx.bus.publish(ChatMessage(text=text, source="gui"))

    def _simulate_voice(self) -> None:
        text, ok = QInputDialog.getText(
            self, "Simulate voice input",
            "What did the mic 'hear'? (publishes /sense/transcript)",
            text="led blue")
        if ok and text.strip():
            self._append_chat("🎤 voice", text.strip())
            self.ctx.bus.publish(Transcript(text=text.strip()))

    def _append_chat(self, who: str, text: str) -> None:
        color = {"you": "#1e88e5", "lilith": "#9c27b0",
                 "🎤 voice": "#43a047"}.get(who, "#888888")
        self.chat_view.append(
            f'<span style="color:{color}"><b>{who}:</b></span> '
            f'{text.replace(chr(10), "<br>")}')

    # ── supervisor verbs ─────────────────────────────────────────

    def _selected_node(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Nodes",
                                    "Select a node row first.")
            return None
        return self.table.item(row, 0).text()

    def _verb_start(self) -> None:
        node = self._selected_node()
        if node:
            self.ctx.supervisor.start(node)

    def _verb_stop(self) -> None:
        node = self._selected_node()
        if node:
            self.ctx.supervisor.stop(node)

    def _verb_restart(self) -> None:
        node = self._selected_node()
        if node:
            self.ctx.supervisor.restart(node)

    def _verb_diagnose(self) -> None:
        node = self._selected_node()
        if not node:
            return
        diag = self.ctx.supervisor.diagnose(node)
        QMessageBox.information(self, f"diagnose {node}",
                                json.dumps(diag, indent=2))

    # ── rendering ────────────────────────────────────────────────

    def _refresh_table(self) -> None:
        rows = self.ctx.supervisor.ls()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            age = row["health_age_s"]
            cells = (
                row["id"], str(row["tier"]), row["backend"], row["state"],
                f"{row['uptime_s']:.0f}s", str(row["restarts"]),
                ("—" if age is None else f"{age:.1f}s"),
            )
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if c == 3 and text != "running":
                    item.setForeground(Qt.red)
                self.table.setItem(r, c, item)

    def _on_msg(self, msg: Any) -> None:
        if msg.topic == "/sense/chat":
            self._append_chat("lilith", msg.text)
        elif msg.topic == "/sense/avatar":
            self.avatar.setText(msg.face)
            self.caption.setText(msg.caption)
        elif msg.topic == "/sense/led":
            self._set_led(msg.color)
        elif msg.topic == "/sense/motor":
            self.lbl_motor.setText(
                f"motor: {msg.speed:+d} "
                f"{'RUNNING' if msg.moving else 'idle'}  pid {msg.pid}")
        elif msg.topic == "/sys/log":
            self.log_view.append(
                f"[{msg.level}] [{msg.source}] {msg.line}")

    def _set_led(self, color: str) -> None:
        self.led_dot.setStyleSheet(
            f"background-color: {color}; border-radius: 13px;"
            " border: 1px solid #555;")


def make_surface(ctx: Any, spec: Any) -> MainWindow:  # noqa: ARG001
    return MainWindow(ctx)
