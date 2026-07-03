"""Shared utility functions for the pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_text(path: Path) -> str:
    """Read file contents as UTF-8 text.

    Args:
        path: Path to the file.

    Returns:
        File contents as a string.

    Raises:
        FileNotFoundError: If the file does not exist.
        OSError: If the file cannot be read.
    """
    return path.read_text(encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write a dictionary to a JSON file with stable formatting.

    Args:
        path: Destination file path.
        payload: Serializable dictionary to write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def resolve_path(path: str | Path) -> Path:
    """Resolve a path string to an absolute Path object.

    Args:
        path: Relative or absolute path.

    Returns:
        Resolved absolute Path.
    """
    return Path(path).expanduser().resolve()
