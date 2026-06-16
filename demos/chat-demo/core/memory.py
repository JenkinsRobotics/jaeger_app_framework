"""Small JSONL memory store for the chat demo."""

from __future__ import annotations

import json
import pathlib

_PATH = pathlib.Path(__file__).parent.parent / ".run" / "memory.jsonl"


class Memory:
    def __init__(self, path: pathlib.Path = _PATH) -> None:
        self.path = path
        self._notes = self._load()

    def _load(self) -> list[str]:
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        notes: list[str] = []
        for line in lines:
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item.get("note"), str):
                notes.append(item["note"])
        return notes

    def remember(self, note: str) -> None:
        if note:
            self._notes.append(note)

    def recall(self) -> list[str]:
        return list(self._notes)

    def clear(self) -> None:
        self._notes.clear()

    def count(self) -> int:
        return len(self._notes)

    def flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(json.dumps({"note": n}) for n in self._notes)
        self.path.write_text((text + "\n") if text else "", encoding="utf-8")
