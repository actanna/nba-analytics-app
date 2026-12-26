"""Small JSON file cache, so pages don't call ESPN on every load."""

import json
import os
import tempfile
import time
from pathlib import Path


def cached(path, max_age, fetch, errors):
    """Return (value, is_stale) from the file at `path`, calling `fetch` when it is too old.

    If `fetch` raises one of `errors`, an older saved copy is returned with is_stale=True.
    With no saved copy, the error is raised.
    """
    path = Path(path)
    saved = _read(path)
    if saved and time.time() - saved["saved_at"] < max_age:
        return saved["value"], False
    try:
        value = fetch()
    except errors:
        if saved:
            return saved["value"], True
        raise
    _write(path, {"saved_at": time.time(), "value": value})
    return value, False


def _read(path):
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return saved if {"saved_at", "value"} <= saved.keys() else None
    except (OSError, ValueError, AttributeError):
        return None


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary file first so another request never reads a half-written one.
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(content, file)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise
