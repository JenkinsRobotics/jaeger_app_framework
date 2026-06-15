"""Memory — a working mini of ``jaeger_os/core/memory/`` (SQLite
conversation + facts store with recall/review). Here: a JSONL of
turns + a notes list, persisted under .run/. State-of-record lives in
Tier 1 — nodes never hold memory (daemon brief, Rule 2)."""

from __future__ import annotations

import json
import pathlib
import time


class Memory:
    def __init__(self, path: str | pathlib.Path | None = None) -> None:
        self.path = pathlib.Path(
            path or pathlib.Path(__file__).parent.parent
            / ".run" / "memory.jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._notes: list[str] = []
        self._count = 0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                self._count += 1
                if entry.get("kind") == "note":
                    self._notes.append(entry.get("text", ""))

    def append(self, source: str, text: str, reply: str) -> None:
        self._write({"kind": "turn", "ts": time.time(),
                     "source": source, "text": text, "reply": reply})

    def remember(self, note: str) -> None:
        self._notes.append(note)
        self._write({"kind": "note", "ts": time.time(), "text": note})

    def recall(self) -> list[str]:
        return list(self._notes)

    def count(self) -> int:
        return self._count

    def flush(self) -> None:
        """JSONL is append-on-write; nothing buffered."""

    def _write(self, entry: dict) -> None:
        self._count += 1
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
