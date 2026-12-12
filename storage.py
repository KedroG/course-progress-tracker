"""storage.py - JSON load/save helpers for Course Tracker.

This module owns all low-level file persistence for JSON data.
Both the app config (stored next to the app) and the per-course
progress file (stored in the course root folder) use these helpers.

Design choices:
- Atomic writes: data is written to a temp file in the same folder,
  then replaced with os.replace(). This prevents a corrupted/half-written
  file if the app is closed mid-save.
- UTF-8 with BOM-tolerant reading (utf-8-sig) so files edited by
  Windows tools are still readable.
- Safe defaults: if a file is missing or invalid JSON, load_json()
  returns the provided default instead of crashing.
"""

from __future__ import annotations

import json
import os
import tempfile
from typing import Any


def load_json(path: str, default: Any) -> Any:
    """Load JSON from *path*. Return *default* if missing or invalid."""
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path: str, data: Any) -> None:
    """Atomically write *data* as pretty JSON to *path*."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp_path, path)
    finally:
        # Clean up the temp file if replace failed.
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
