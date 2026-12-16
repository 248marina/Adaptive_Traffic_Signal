"""Provenance: which files back the dashboard, how fresh they are, what the
repository's own consistency checks say.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .store import num, store

TEXT_SUFFIXES = {".csv", ".txt", ".json", ".md"}


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(config.REPO_ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def _row_count(path: Path) -> int | None:
    if path.suffix.lower() != ".csv":
        return None
    return len(store.csv(path))


def _inventory() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    roots = [config.M2_OUT, config.M3_OUT, config.M4_OUT, config.M5_SHAP]
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            st = path.stat()
            items.append(
                {
                    "path": _rel(path),
                    "suffix": path.suffix.lower().lstrip("."),
                    "rows": _row_count(path),
                    "bytes": st.st_size,
                    "modified": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                }
            )
    return items


def _image_summary() -> dict[str, Any]:
    files = [
        p
        for root in (config.M2_OUT, config.M3_OUT, config.M4_OUT, config.M5_SHAP)
        if root.is_dir()
        for p in root.rglob("*.png")
        if p.is_file()
    ]
    return {
        "count": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "folders": sorted({_rel(p.parent) for p in files}),
    }


def git_commit() -> dict[str, Any] | None:
    head = config.REPO_ROOT / ".git" / "HEAD"
    if not head.is_file():
        return None
    try:
        body = head.read_text().strip()
    except OSError:
        return None
    sha = None
    ref = None
    if body.startswith("ref: "):
        ref = body[5:].strip()
        ref_file = config.REPO_ROOT / ".git" / ref
        if ref_file.is_file():
            sha = ref_file.read_text().strip()
    else:
        sha = body
    if not sha:
        return None
    return {"sha": sha, "short": sha[:7], "ref": ref}


def freshness() -> dict[str, Any]:
    """Newest result file, and whether the per-method table still covers every run.

    The coverage check compares the run count in comparison_long.csv with the
    n_runs column of comparison_by_method.csv. If an experiment was rerun and
    build_comparison.py was not, the two disagree and the dashboard says so
    instead of showing a table that silently drops runs.
    """
    from .store import num

    stamps = []
    for path in (
        config.M4_OUT / "comparison_by_method.csv",
        config.M4_OUT / "comparison_long.csv",
        config.M4_OUT / "significance.csv",
        config.M4_OUT / "improvement.csv",
        config.M2_OUT / "eval_summary.csv",
        config.M3_OUT / "eval_summary_ppo.csv",
    ):
        if path.is_file():
            stamps.append((path.stat().st_mtime, path))
    if not stamps:
        return {"newest": None, "newest_file": None, "coverage_ok": None, "detail": None}
    newest_mtime, newest_path = max(stamps, key=lambda s: s[0])

    counts: dict[tuple[str, str], int] = {}
    for row in store.csv(config.M4_OUT / "comparison_long.csv"):
        key = (row.get("scenario", ""), row.get("method", ""))
        counts[key] = counts.get(key, 0) + 1
    table = {
        (row.get("scenario", ""), row.get("method", "")): int(num(row.get("n_runs")) or 0)
        for row in store.csv(config.M4_OUT / "comparison_by_method.csv")
    }
    coverage_ok = None
    detail = None
    if counts and table:
        missing = [k for k, n in counts.items() if table.get(k, 0) != n]
        coverage_ok = not missing
        if missing:
            detail = "run-level data is newer than the per-method table for: " + ", ".join(
                f"{s}/{m} ({counts[(s, m)]} runs vs {table.get((s, m), 0)})" for s, m in missing[:4]
            )
    return {
        "newest": datetime.fromtimestamp(newest_mtime, tz=timezone.utc).isoformat(),
        "newest_file": _rel(newest_path),
        "coverage_ok": coverage_ok,
        "detail": detail,
    }


def provenance() -> dict[str, Any]:
    checks = []
    for row in store.csv(config.M4_OUT / "data_checks.csv"):
        checks.append(
            {
                "check": row.get("check", ""),
                "detail": row.get("detail", ""),
                "result": row.get("result", ""),
            }
        )
    tables_md = store.text(config.M4_OUT / "tables.md")
    report = store.text(config.REPO_ROOT / "comparison_analysis" / "REPORT.md")
    dictionary = store.text(config.REPO_ROOT / "docs" / "DATA_DICTIONARY.md")
    return {
        "repo": {
            "url": config.REPO_URL,
            "root": str(config.REPO_ROOT),
            "commit": git_commit(),
        },
        "inventory": _inventory(),
        "images": _image_summary(),
        "checks": checks,
        "tables_md": tables_md,
        "report_md": report,
        "data_dictionary_md": dictionary,
        "freshness": freshness(),
    }
