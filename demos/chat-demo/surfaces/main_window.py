"""PySide shell for chat-demo."""

from __future__ import annotations

import html
import json
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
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
from core.messages import ChatMessage

_COLUMNS = ("id", "tier", "backend", "state", "uptime", "restarts",
            "health age")


class MainWindow(QMainWindow):
    def __init__(self, ctx: Any) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("chat-demo — agentic companion")
        self.resize(980, 620)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        left = QVBoxLayout()
        chat_box = QGroupBox("Chat")
        cb = QVBoxLayout()
        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_view.setFont(QFont("Menlo", 11))
        cb.addWidget(self.chat_view)
        row = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText(
            "try: hi · remember tea at 5 · recall · status · adapter")
        self.chat_input.returnPressed.connect(self._send_chat)
        btn_send = QPushButton("Send")
        btn_send.clicked.connect(self._send_chat)
        row.addWidget(self.chat_input)
        row.addWidget(btn_send)
        cb.addLayout(row)
        chat_box.setLayout(cb)
        left.addWidget(chat_box, 1)
        root.addLayout(left, 3)

        right = QVBoxLayout()
        state_box = QGroupBox("Agent")
        sb = QVBoxLayout()
        self.agent_state = QLabel("state: booting")
        self.agent_state.setFont(QFont("Menlo", 11))
        sb.addWidget(self.agent_state)
        state_box.setLayout(sb)
        right.addWidget(state_box)

        nodes_box = QGroupBox("Nodes")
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

        log_box = QGroupBox("Log (/sys/log)")
        lb = QVBoxLayout()
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Menlo", 10))
        lb.addWidget(self.log_view)
        log_box.setLayout(lb)
        right.addWidget(log_box, 1)
        root.addLayout(right, 2)

        self._bridge = make_bus_bridge(ctx.bus, [
            "/sense/chat_reply", "/sense/agent_state", "/sys/log",
        ])
        self._bridge.message.connect(self._on_msg)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_table)
        self._timer.start(500)
        self._refresh_table()
        self._append_chat("system", "chat-demo online.")

    def _send_chat(self) -> None:
        text = self.chat_input.text().strip()
        if not text:
            return
        self.chat_input.clear()
        self._append_chat("you", text)
        self.ctx.bus.publish(ChatMessage(text=text, source="gui"))

    def _append_chat(self, who: str, text: str) -> None:
        color = {"you": "#1e88e5", "agent": "#7b1fa2"}.get(who, "#666666")
        self.chat_view.append(
            f'<span style="color:{color}"><b>{html.escape(who)}:</b></span> '
            f'{html.escape(text).replace(chr(10), "<br>")}')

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
        QMessageBox.information(
            self, f"diagnose {node}",
            json.dumps(self.ctx.supervisor.diagnose(node), indent=2))

    def _refresh_table(self) -> None:
        rows = self.ctx.supervisor.ls()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            age = row["health_age_s"]
            cells = (
                row["id"], str(row["tier"]), row["backend"], row["state"],
                f"{row['uptime_s']:.0f}s", str(row["restarts"]),
                "-" if age is None else f"{age:.1f}s",
            )
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if c == 3 and text != "running":
                    item.setForeground(Qt.red)
                self.table.setItem(r, c, item)

    def _on_msg(self, msg: Any) -> None:
        if msg.topic == "/sense/chat_reply":
            self._append_chat("agent", msg.text)
        elif msg.topic == "/sense/agent_state":
            self.agent_state.setText(
                f"state: {msg.state}  adapter: {msg.adapter}")
        elif msg.topic == "/sys/log":
            self.log_view.append(
                f"[{msg.level}] [{msg.source}] {msg.line}")

    def close(self) -> bool:  # noqa: D102 - SurfaceManager teardown
        self._bridge.close()
        return super().close()


def make_surface(ctx: Any, spec: Any) -> MainWindow:  # noqa: ARG001
    return MainWindow(ctx)
