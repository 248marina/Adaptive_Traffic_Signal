"""File reading with mtime-based caching.

Every read goes through here so that a rerun of an experiment (which rewrites
the CSV in place) is picked up on the next request instead of being served from
a stale cache.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def num(value: Any) -> float | None:
    """Parse a CSV cell to float, treating the writers' NaN/empty markers as missing."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        f = float(value)
    else:
        text = str(value).strip()
        if text == "" or text.lower() in {"nan", "n/a", "not recorded", "none", "null"}:
            return None
        try:
            f = float(text)
        except ValueError:
            return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return f


class Store:
    def __init__(self) -> None:
        self._csv: dict[Path, tuple[tuple[int, int], list[dict[str, str]]]] = {}
        self._text: dict[Path, tuple[tuple[int, int], str]] = {}
        self._json: dict[Path, tuple[tuple[int, int], Any]] = {}

    @staticmethod
    def _stamp(path: Path) -> tuple[int, int]:
        st = path.stat()
        return (st.st_mtime_ns, st.st_size)

    def exists(self, path: Path) -> bool:
        return path.is_file()

    def csv(self, path: Path) -> list[dict[str, str]]:
        if not path.is_file():
            return []
        stamp = self._stamp(path)
        hit = self._csv.get(path)
        if hit and hit[0] == stamp:
            return hit[1]
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            rows = [dict(row) for row in csv.DictReader(fh)]
        self._csv[path] = (stamp, rows)
        return rows

    def text(self, path: Path) -> str | None:
        if not path.is_file():
            return None
        stamp = self._stamp(path)
        hit = self._text.get(path)
        if hit and hit[0] == stamp:
            return hit[1]
        body = path.read_text(encoding="utf-8-sig", errors="replace")
        self._text[path] = (stamp, body)
        return body

    def json(self, path: Path) -> Any:
        if not path.is_file():
            return None
        stamp = self._stamp(path)
        hit = self._json.get(path)
        if hit and hit[0] == stamp:
            return hit[1]
        try:
            body = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError:
            return None
        self._json[path] = (stamp, body)
        return body

    def modified(self, path: Path) -> str | None:
        if not path.is_file():
            return None
        return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


store = Store()
