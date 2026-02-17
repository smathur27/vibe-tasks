from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    """Load JSON from disk. If file doesn't exist, return a sensible default."""
    if not path.exists():
        return {"tasks": [], "next_id": 1}

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Backward/format safety
    if not isinstance(data, dict):
        return {"tasks": [], "next_id": 1}
    data.setdefault("tasks", [])
    data.setdefault("next_id", 1)
    return data


def save_json(path: Path, data: Any) -> None:
    """Save JSON to disk (pretty-printed)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
