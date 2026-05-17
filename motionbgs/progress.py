from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from motionbgs.models import ProgressState


class ProgressStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> ProgressState | None:
        if not self.path.exists():
            return None

        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return ProgressState(**payload)

    def save(self, state: ProgressState) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(asdict(state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
