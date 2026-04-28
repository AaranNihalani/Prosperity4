"""Small shared helpers used across the toolkit implementation."""

from __future__ import annotations

from pathlib import Path


def ensure_directory(path: str | Path) -> Path:
    value = Path(path)
    value.mkdir(parents=True, exist_ok=True)
    return value


def infer_round_from_name(path: str | Path) -> int:
    parts = Path(path).parts
    for part in parts:
        lower = part.lower().replace("_", " ")
        if lower.startswith("round "):
            suffix = lower.split("round ", 1)[1].strip()
            if suffix.isdigit():
                return int(suffix)
    return 0
