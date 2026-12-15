"""Explainability: SHAP findings for the PPO policy, and the surrogate
explanations for the Q-table.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import config
from .data import clean
from .store import num, store

FEATURE_LABELS = {
    "phase_is_0": "Current phase is 0",
    "phase_is_1": "Current phase is 1",
    "min_green_passed": "Minimum green passed",
    "density_ph0_laneA": "Density, phase 0 lane A",
    "density_ph0_laneB": "Density, phase 0 lane B",
    "density_ph1_laneA": "Density, phase 1 lane A",
    "density_ph1_laneB": "Density, phase 1 lane B",
    "queue_ph0_laneA": "Queue, phase 0 lane A",
    "queue_ph0_laneB": "Queue, phase 0 lane B",
    "queue_ph1_laneA": "Queue, phase 1 lane A",
    "queue_ph1_laneB": "Queue, phase 1 lane B",
}

FEATURE_GROUP = {
    "density": "density",
    "queue": "queue",
    "phase": "phase",
    "min_green": "min_green",
}

TARGET_LABELS = {
    "phase1": "P(policy picks green phase 1)",
    "switch": "P(the light switches to the other green phase)",
}

MODEL_LABELS = {
    "single_s1": "PPO 300k, single-demand, seed 1",
    "single_s2": "PPO 300k, single-demand, seed 2",
    "multi_s1": "PPO 600k, multi-demand, seed 1",
    "multi_s2": "PPO 600k, multi-demand, seed 2",
}


def _group_of(feature: str) -> str:
    if feature.startswith("density"):
        return "density"
    if feature.startswith("queue"):
        return "queue"
    if feature.startswith("phase"):
        return "phase"
    return "min_green"


def _importance(path: Path) -> list[dict[str, Any]]:
    rows = store.csv(path)
    out: list[dict[str, Any]] = []
    for row in rows:
        if not row:
            continue
        keys = list(row.keys())
        name = row.get("feature") or row.get("")
        if not name:
            name = row.get(keys[0], "")
        value = num(row.get("mean_abs_shap"))
        if value is None:
            for key in keys[1:]:
                candidate = num(row.get(key))
                if candidate is not None:
                    value = candidate
                    break
        out.append(
            {
                "feature": name,
                "label": FEATURE_LABELS.get(name, name),
                "group": _group_of(name),
                "mean_abs_shap": clean(value),
            }
        )
    out.sort(key=lambda r: (r["mean_abs_shap"] or 0), reverse=True)
    return out


def _shap_distribution(path: Path) -> dict[str, Any]:
    """Per-feature SHAP values for one model and target (400 explained decisions)."""
    rows = store.csv(path)
    if not rows:
        return {"features": [], "values": {}, "n": 0, "p_target": []}
    features = [k for k in rows[0].keys() if k and k != "p_target"]
    values: dict[str, list[float]] = {}
    for feature in features:
        column = []
        for row in rows:
            v = num(row.get(feature))
            if v is not None:
                column.append(round(v, 6))
        values[feature] = column
    p_target = [v for v in (num(r.get("p_target")) for r in rows) if v is not None]
    return {
        "features": [
            {"feature": f, "label": FEATURE_LABELS.get(f, f), "group": _group_of(f)}
            for f in features
        ],
        "values": values,
        "n": len(rows),
        "p_target": [round(v, 6) for v in p_target],
    }


def _compare_models() -> list[dict[str, Any]]:
    out = []
    for row in store.csv(config.M5_SHAP / "compare_models.csv"):
        model = row.get("model", "")
        out.append(
            {
                "model": model,
                "label": MODEL_LABELS.get(model, model),
                "target": row.get("target", ""),
                "target_label": TARGET_LABELS.get(row.get("target", ""), row.get("target", "")),
                "share_density": clean(num(row.get("share_density"))),
                "share_queue": clean(num(row.get("share_queue"))),
                "share_phase": clean(num(row.get("share_phase"))),
                "switch_rate": clean(num(row.get("switch_rate"))),
                "rule_agreement": clean(num(row.get("rule_agreement"))),
                "faith_ratio": clean(num(row.get("faith_ratio"))),
                "rank_spearman_seed": clean(num(row.get("rank_spearman_seed"))),
            }
        )
    return out


def _parse_q_summary(body: str | None) -> dict[str, Any]:
    empty = {
        "agents": [],
        "mean_fidelity": None,
        "majority_baseline": None,
        "caveats": [],
        "examples": [],
        "focus_agent": None,
    }
    if not body:
        return empty
    agents: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in body.splitlines():
        m = re.match(
            r"^(\d+): fidelity=([\d.]+) majority=([\d.]+) depth8_fidelity=([\d.]+) "
            r"change_fidelity=([\d.]+)(.*)$",
            line.strip(),
        )
        if m:
            current = {
                "agent": int(m.group(1)),
                "fidelity": float(m.group(2)),
                "majority": float(m.group(3)),
                "depth8_fidelity": float(m.group(4)),
                "change_fidelity": float(m.group(5)),
                "low_fidelity": "LOW-FIDELITY" in m.group(6),
                "top3": [],
            }
            agents.append(current)
            continue
        m = re.match(r"^\s+top_3=(.*)$", line)
        if m and current is not None:
            for chunk in m.group(1).split(","):
                chunk = chunk.strip()
                if ":" in chunk:
                    name, value = chunk.rsplit(":", 1)
                    current["top3"].append(
                        {"feature": name, "value": clean(num(value))}
                    )

    mean_m = re.search(
        r"Mean held-out fidelity over agents:\s*([\d.]+)\s*\(majority baseline\s*([\d.]+)\)",
        body,
    )

    caveats: list[str] = []
    in_caveats = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("caveats"):
            in_caveats = True
            continue
        if in_caveats:
            if stripped.startswith("- "):
                caveats.append(stripped[2:].strip())
            elif stripped and not stripped.startswith("-"):
                in_caveats = False

    examples: list[dict[str, Any]] = []
    lines = body.splitlines()
    for i, line in enumerate(lines):
        m = re.match(
            r"^Decision at sim_time=([\d.]+): switched phase (\d+) -> (\d+); "
            r"Q-values=\[([^\]]*)\]; state_known=(\d+)",
            line.strip(),
        )
        if m:
            rule_line = lines[i + 1].strip() if i + 1 < len(lines) else ""
            rule = re.sub(r"^surrogate \((agrees|differs)\):\s*", "", rule_line)
            examples.append(
                {
                    "sim_time": float(m.group(1)),
                    "from_phase": int(m.group(2)),
                    "to_phase": int(m.group(3)),
                    "q_values": [clean(num(v)) for v in m.group(4).split(",")],
                    "state_known": m.group(5) == "1",
                    "rule": rule,
                    "agrees": "agrees" in rule_line,
                }
            )

    focus = re.search(r"Focus agent:\s*(\d+)", body)

    return {
        "agents": agents,
        "mean_fidelity": float(mean_m.group(1)) if mean_m else None,
        "majority_baseline": float(mean_m.group(2)) if mean_m else None,
        "caveats": caveats,
        "examples": examples,
        "focus_agent": int(focus.group(1)) if focus else None,
    }


def xai() -> dict[str, Any]:
    models: list[dict[str, Any]] = []
    tags = [p for p in sorted(config.M5_SHAP.glob("*")) if p.is_dir()]
    for tag_dir in tags:
        tag = tag_dir.name
        entry: dict[str, Any] = {
            "tag": tag,
            "label": MODEL_LABELS.get(tag, tag),
            "importance": {},
            "tests": store.json(tag_dir / "tests.json"),
            "tests_txt": store.text(tag_dir / "tests.txt"),
        }
        for target in ("phase1", "switch"):
            imp_path = tag_dir / f"importance_{target}.csv"
            if imp_path.is_file():
                entry["importance"][target] = _importance(imp_path)
                entry["shap_" + target] = _shap_distribution(tag_dir / f"shap_{target}.csv")
        models.append(entry)

    return {
        "models": models,
        "compare_models": _compare_models(),
        "targets": [{"key": k, "label": v} for k, v in TARGET_LABELS.items()],
        "feature_labels": FEATURE_LABELS,
        "q_learning": _parse_q_summary(store.text(config.M2_OUT / "xai_summary.txt")),
    }
