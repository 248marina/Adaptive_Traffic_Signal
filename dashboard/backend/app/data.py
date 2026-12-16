"""Reads the repository's result files into the shapes the dashboard renders.

Nothing here invents a number. Every value comes from a committed CSV in
qlearning_agent/, ppo_agent/, comparison_analysis/ and explainability/,
and every derived figure (a percentage, a verdict, a
ranking) is computed from those values on each request.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

from . import config
from .naming import (
    METRICS,
    METRIC_BY_KEY,
    method_kind,
    method_label,
    method_sort_key,
    SCENARIO_NOTES,
    scenario_label,
    scenario_sort_key,
)
from .store import num, store


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #

def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _stdev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    m = sum(values) / len(values)
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(var)


def clean(value: float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value


# --------------------------------------------------------------------------- #
# per-method comparison table
# --------------------------------------------------------------------------- #

def _aggregate_long(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Rebuild the per-method table from the run-level file (fallback path)."""
    groups: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        groups.setdefault((row.get("scenario", ""), row.get("method", "")), []).append(row)
    out: list[dict[str, Any]] = []
    for (scenario, method), group in groups.items():
        item: dict[str, Any] = {
            "scenario": scenario,
            "method": method,
            "n_runs": len(group),
            "n_models": len({r.get("variant") for r in group}),
            "eval_seeds": sorted({int(num(r.get("eval_seed")) or 0) for r in group}),
            "metrics": {},
        }
        for metric in METRICS:
            vals = [v for v in (num(r.get(metric["key"])) for r in group) if v is not None]
            item["metrics"][metric["key"]] = {
                "mean": _mean(vals),
                "std": _stdev(vals),
                "min": min(vals) if vals else None,
                "max": max(vals) if vals else None,
                "std_models": None,
            }
        out.append(item)
    return out


def comparison_rows(scenario: str | None = None) -> dict[str, Any]:
    raw = store.csv(config.M4_OUT / "comparison_by_method.csv")
    built: list[dict[str, Any]] = []

    if raw:
        for row in raw:
            metrics = {}
            for metric in METRICS:
                key = metric["key"]
                metrics[key] = {
                    "mean": clean(num(row.get(f"{key}_mean"))),
                    "std": clean(num(row.get(f"{key}_std"))),
                    "min": clean(num(row.get(f"{key}_min"))),
                    "max": clean(num(row.get(f"{key}_max"))),
                    "std_models": clean(num(row.get(f"{key}_std_models"))),
                }
            built.append(
                {
                    "scenario": row.get("scenario", ""),
                    "method": row.get("method", ""),
                    "n_runs": int(num(row.get("n_runs")) or 0),
                    "n_models": int(num(row.get("n_models")) or 0),
                    "eval_seeds": [int(s) for s in re.findall(r"\d+", row.get("eval_seeds") or "")],
                    "metrics": metrics,
                    "source": "comparison_analysis/outputs/comparison_by_method.csv",
                }
            )
    else:
        built = _aggregate_long(store.csv(config.M4_OUT / "comparison_long.csv"))

    improvement = {
        (r.get("scenario"), r.get("method")): r
        for r in store.csv(config.M4_OUT / "improvement.csv")
    }
    for item in built:
        imp = improvement.get((item["scenario"], item["method"]), {})
        item["improvement"] = {
            "vs_fixed_pct": {
                m["key"]: clean(num(imp.get(f"{m['key']}_vs_fixed_pct"))) for m in METRICS
            },
            "vs_best_cyclic_pct": {
                m["key"]: clean(num(imp.get(f"{m['key']}_vs_best_cyclic_pct"))) for m in METRICS
            },
            "best_cyclic_baseline": imp.get("best_cyclic_baseline") or None,
        }
        item["label"] = method_label(item["method"])
        item["kind"] = method_kind(item["method"])

    scenarios = sorted({i["scenario"] for i in built}, key=scenario_sort_key)
    if scenario:
        built = [i for i in built if i["scenario"] == scenario]
    built.sort(key=lambda i: method_sort_key(i["method"]))

    return {
        "scenario": scenario,
        "scenario_label": scenario_label(scenario) if scenario else None,
        "scenario_note": SCENARIO_NOTES.get(scenario) if scenario else None,
        "scenarios": [{"key": s, "label": scenario_label(s)} for s in scenarios],
        "methods": built,
        "metrics": METRICS,
    }


def runs(scenario: str | None = None) -> dict[str, Any]:
    rows = store.csv(config.M4_OUT / "comparison_long.csv")
    out = []
    for row in rows:
        if scenario and row.get("scenario") != scenario:
            continue
        out.append(
            {
                "scenario": row.get("scenario", ""),
                "method": row.get("method", ""),
                "label": method_label(row.get("method", "")),
                "kind": method_kind(row.get("method", "")),
                "variant": row.get("variant", ""),
                "train_seed": clean(num(row.get("train_seed"))),
                "eval_seed": clean(num(row.get("eval_seed"))),
                "metrics": {m["key"]: clean(num(row.get(m["key"]))) for m in METRICS},
                "source_file": row.get("source_file", ""),
            }
        )
    out.sort(
        key=lambda r: (
            scenario_sort_key(r["scenario"]),
            method_sort_key(r["method"]),
            r["eval_seed"] or 0,
        )
    )
    return {"scenario": scenario, "runs": out, "count": len(out)}


# --------------------------------------------------------------------------- #
# significance
# --------------------------------------------------------------------------- #

def significance(metric: str | None = None, scenario: str | None = None) -> dict[str, Any]:
    rows = store.csv(config.M4_OUT / "significance.csv")
    out = []
    for row in rows:
        key = row.get("metric", "")
        if metric and key != metric:
            continue
        if scenario and row.get("scenario") != scenario:
            continue
        p = clean(num(row.get("p")))
        diff = clean(num(row.get("diff")))
        info = METRIC_BY_KEY.get(key, {})
        better = info.get("better", "lower")
        if diff is None:
            direction = None
        elif diff == 0:
            direction = "tie"
        else:
            direction = "a" if ((diff < 0) == (better == "lower")) else "b"
        contrast = row.get("contrast", "")
        a, _, b = contrast.partition(" vs ")
        out.append(
            {
                "contrast": contrast,
                "a": a,
                "b": b,
                "a_label": method_label(a),
                "b_label": method_label(b),
                "metric": key,
                "metric_label": info.get("label", key),
                "unit": info.get("unit"),
                "better": better,
                "scenario": row.get("scenario", ""),
                "n_pairs": int(num(row.get("n_pairs")) or 0),
                "mean_a": clean(num(row.get("mean_a"))),
                "mean_b": clean(num(row.get("mean_b"))),
                "diff": diff,
                "pct_change": clean(num(row.get("pct_change"))),
                "t": clean(num(row.get("t"))),
                "p": p,
                "cohen_dz": clean(num(row.get("cohen_dz"))),
                "ci95_low": clean(num(row.get("ci95_low"))),
                "ci95_high": clean(num(row.get("ci95_high"))),
                "seeds": row.get("seeds", ""),
                "test": row.get("test", ""),
                "note": row.get("note", ""),
                "established": (p is not None and p < 0.05),
                "better_side": direction,
            }
        )
    out.sort(key=lambda r: (r["p"] if r["p"] is not None else 1e9))
    return {"rows": out, "count": len(out), "alpha": 0.05}
