from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class LoadError(ValueError):
    """Raised when a dependabot config cannot be read or parsed."""


def load_config(path: str | Path) -> dict[str, Any] | list[Any] | Any:
    p = Path(path)
    if not p.exists():
        raise LoadError(f"File not found: {p}")
    if not p.is_file():
        raise LoadError(f"Not a file: {p}")
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        raise LoadError(f"Cannot read file: {p}: {exc}") from exc
    if not text.strip():
        raise LoadError(f"File is empty: {p}")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise LoadError(f"YAML parse error in {p}: {exc}") from exc
    return data
