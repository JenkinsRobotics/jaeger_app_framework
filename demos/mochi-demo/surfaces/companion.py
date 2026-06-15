"""The companion — Mochi's GUI (``gui/mochi_companion.py``: Library +
Home + Settings + the skin-driven mini window), formatted.

One shell process: the Library (modes + MochiScript run/stop), the
virtual display rendering the animation node's frames, the node table
(Mochi's "Active nodes" card → the supervisor), Settings (brightness),
the log, and "Open Mini Window" — Mochi's signature child window,
in-process exactly as Mochi itself chose (single Dock icon).
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.surfaces import make_bus_bridge
from core.messages import DisplayConfig, ModeCommand, ScriptCommand

_COLUMNS = ("id", "tier", "backend", "state", "uptime", "restarts",
            "health age")
_SCRIPTS_DIR = pathlib.Path(__file__).parent.parent / "scripts"


def _frame_to_pixmap(msg: Any, scale: int) -> QPixmap | None:
    w, h = msg.width, msg.height
    if not w or not h or len(msg.pixels) < w * h:
        return None
    img = QImage(w, h, QImage.Format_RGB32)
    for y in range(h):
        for x in range(w):
            img.setPixel(x, y, 0xFF000000 | msg.pixels[y * w + x])
    return QPixmap.fromImage(
        img.scaled(w * scale, h * scale, Qt.KeepAspectRatio,
                   Qt.FastTransformation))


class DisplayLabel(QLabel):
    """The virtual pixel display (Mochi's vdisplay)."""

    def __init__(self, scale: int = 14) -> None:
        super().__init__("waiting for frames…")
        self.scale = scale
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background-color: #000; border: 1px solid #444;")
        self.setMinimumSize(32 * scale, 16 * scale)

    def show_frame(self, msg: Any) -> None:
        pix = _frame_to_pixmap(msg, self.scale)
        if pix is not None:
            self.setPixmap(pix)


class MiniWindow(QWidget):
    """Mochi's mini window: frameless, always-on-top, just the
    display — an in-process child (their own commit history's call),
    closable, repeatable."""

    def __init__(self, ctx: Any) -> None:
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setWindowTitle("Mochi mini")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        self.display = DisplayLabel(scale=8)
        layout.addWidget(self.display)
        self._bridge = make_bus_bridge(ctx.bus, ["/sense/frame"])
        self._bridge.message.connect(self.display.show_frame)

    def closeEvent(self, event: Any) -> None:  # noqa: N802 — Qt API
        self._bridge.close()
        event.accept()


class CompanionWindow(QMainWindow):
    def __init__(self, ctx: Any) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("Mochi Demo — companion (Jaeger app format)")
        self.resize(1060, 640)
        self._minis: list[MiniWindow] = []

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        # ── left: display + library ──────────────────────────────
        left = QVBoxLayout()
        disp_box = QGroupBox("Display (animation node — a SUBPROCESS)")
        db = QVBoxLayout()
        self.display = DisplayLabel(scale=14)
        db.addWidget(self.display)
        self.lbl_frame = QLabel("mode: — · frame —")
        self.lbl_frame.setFont(QFont("Menlo", 10))
        db.addWidget(self.lbl_frame)
        disp_box.setLayout(db)
        left.addWidget(disp_box)

        lib_box = QGroupBox("Library (Mochi's modes + MochiScript)")
        lb = QVBoxLayout()
        modes = QHBoxLayout()
        for mode in ("rainbow", "scanner", "pulse", "sparkle", "off"):
            btn = QPushButton(mode.capitalize())
            btn.clicked.connect(
                lambda _=False, m=mode: self.ctx.bus.publish(
                    ModeCommand(mode=m)))
            modes.addWidget(btn)
        lb.addLayout(modes)
        script_row = QHBoxLayout()
        script_row.addWidget(QLabel("Script:"))
        self.script_combo = QComboBox()
        for path in sorted(_SCRIPTS_DIR.glob("*.mscript")):
            self.script_combo.addItem(path.stem)
        btn_run = QPushButton("Run")
        btn_run.clicked.connect(self._run_script)
        btn_stop = QPushButton("Stop")
        btn_stop.clicked.connect(
            lambda: self.ctx.bus.publish(ScriptCommand(action="stop")))
        script_row.addWidget(self.script_combo)
        script_row.addWidget(btn_run)
        script_row.addWidget(btn_stop)
        lb.addLayout(script_row)
        bright_row = QHBoxLayout()
        bright_row.addWidget(QLabel("Brightness:"))
        self.brightness = QSlider(Qt.Horizontal)
        self.brightness.setRange(5, 100)
        self.brightness.setValue(100)
        self.brightness.valueChanged.connect(
            lambda v: self.ctx.bus.publish(
                DisplayConfig(brightness=v / 100.0)))
        bright_row.addWidget(self.brightness)
        lb.addLayout(bright_row)
        btn_mini = QPushButton("Open Mini Window")
        btn_mini.clicked.connect(self._open_mini)
        lb.addWidget(btn_mini)
        lib_box.setLayout(lb)
        left.addWidget(lib_box)
        left.addStretch()
        root.addLayout(left, 3)

        # ── right: nodes + log ───────────────────────────────────
        right = QVBoxLayout()
        nodes_box = QGroupBox(
            "Active nodes (llm ships enabled=false — Start it by hand)")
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
        lg = QVBoxLayout()
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Menlo", 10))
        lg.addWidget(self.log_view)
        log_box.setLayout(lg)
        right.addWidget(log_box, 1)
        root.addLayout(right, 3)

        self._bridge = make_bus_bridge(ctx.bus, ["/sense/frame",
                                                 "/sys/log"])
        self._bridge.message.connect(self._on_msg)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_table)
        self._timer.start(500)
        self._refresh_table()

    # ── verbs ────────────────────────────────────────────────────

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

    # ── library / windows ────────────────────────────────────────

    def _run_script(self) -> None:
        name = self.script_combo.currentText()
        if name:
            self.ctx.bus.publish(ScriptCommand(action="run", name=name))

    def _open_mini(self) -> None:
        mini = MiniWindow(self.ctx)
        self._minis.append(mini)
        mini.show()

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
        if msg.topic == "/sense/frame":
            self.display.show_frame(msg)
            self.lbl_frame.setText(
                f"mode: {msg.mode} · frame {msg.seq}")
        elif msg.topic == "/sys/log":
            self.log_view.append(
                f"[{msg.level}] [{msg.source}] {msg.line}")

    def close(self) -> bool:  # noqa: D102 — SurfaceManager teardown
        for mini in self._minis:
            mini.close()
        self._bridge.close()
        return super().close()


def make_surface(ctx: Any, spec: Any) -> CompanionWindow:  # noqa: ARG001
    return CompanionWindow(ctx)
