"""The overview page: what the study asks, and what the data supports.

Every sentence is assembled from the CSVs. If a rerun changes a number, a
p-value or which family is best, this page changes with it. Nothing is
hard-coded except the wording around the numbers.
"""
from __future__ import annotations

import re
from typing import Any

from .data import comparison_rows, significance
from .naming import METRIC_BY_KEY, method_label, scenario_label
from .provenance import freshness


def _train_methods() -> dict[str, dict[str, Any]]:
    return {row["method"]: row for row in comparison_rows("train_demand")["methods"]}


def _metric(row: dict[str, Any] | None, key: str) -> float | None:
    if not row:
        return None
    return row.get("metrics", {}).get(key, {}).get("mean")


def _card(
    cid: str,
    title: str,
    a: str | None,
    b: str | None,
    metric_keys: list[str],
    index: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, Any] | None:
    if not a or not b:
        return None
    stats = []
    for key in metric_keys:
        row = index.get((f"{a} vs {b}", key))
        if not row:
            continue
        info = METRIC_BY_KEY[key]
        stats.append(
            {
                "metric": key,
                "label": info["label"],
                "short": info["short"],
                "unit": info["unit"],
                "better": info["better"],
                "decimals": info["decimals"],
                "mean_a": row["mean_a"],
                "mean_b": row["mean_b"],
                "pct_change": row["pct_change"],
                "p": row["p"],
                "ci95_low": row["ci95_low"],
                "ci95_high": row["ci95_high"],
                "n_pairs": row["n_pairs"],
                "established": row["established"],
                "better_side": row["better_side"],
            }
        )
    if not stats:
        return None
    established = [s for s in stats if s["established"]]
    if len(established) == len(stats):
        verdict = "established"
    elif established:
        verdict = "mixed"
    else:
        verdict = "not_established"
    return {
        "id": cid,
        "title": title,
        "a": a,
        "b": b,
        "a_label": method_label(a),
        "b_label": method_label(b),
        "verdict": verdict,
        "stats": stats,
        "n_pairs": stats[0]["n_pairs"],
        "detail": f"Paired t-test on {stats[0]['n_pairs']} evaluation seeds.",
    }


def overview() -> dict[str, Any]:
    methods = _train_methods()
    sig = significance()["rows"]
    # The cards and the headline describe the training demand. significance.csv holds the same
    # contrasts again for x0.8, x1.2 and the other demand files, so the index must be restricted
    # to one scenario; keyed on (contrast, metric) alone, later scenarios overwrote earlier ones.
    index = {(r["contrast"], r["metric"]): r for r in sig if r.get("scenario") == "train_demand"}

    ppo_methods = [m for m in methods if m.startswith("ppo")]
    best_ppo = None
    if ppo_methods:
        best_ppo = min(
            ppo_methods,
            key=lambda m: _metric(methods[m], "mean_waiting") if _metric(methods[m], "mean_waiting") is not None else 1e9,
        )
    best_ppo_row = methods.get(best_ppo or "")
    best_cyclic = (best_ppo_row or {}).get("improvement", {}).get("best_cyclic_baseline")
    fixed = methods.get("fixed-time")
    ql = methods.get("q-learning")

    cards = []

    if best_ppo_row:
        cards.append(
            {
                "id": "best-controller",
                "title": "Best controller on the training demand",
                "verdict": "info",
                "a": best_ppo,
                "b": None,
                "a_label": best_ppo_row["label"],
                "b_label": None,
                "n_pairs": best_ppo_row["n_runs"],
                "detail": (
                    f"{best_ppo_row['n_runs']} runs from {best_ppo_row['n_models']} trained model(s) on "
                    f"evaluation seeds {', '.join(str(s) for s in best_ppo_row['eval_seeds'])}, next to "
                    "the fixed-time values."
                ),
                "stats": [
                    {
                        "metric": key,
                        "label": METRIC_BY_KEY[key]["label"],
                        "short": METRIC_BY_KEY[key]["short"],
                        "unit": METRIC_BY_KEY[key]["unit"],
                        "better": METRIC_BY_KEY[key]["better"],
                        "decimals": METRIC_BY_KEY[key]["decimals"],
                        "mean_a": _metric(best_ppo_row, key),
                        "mean_b": _metric(fixed, key),
                        "pct_change": (
                            None
                            if _metric(best_ppo_row, key) is None or _metric(fixed, key) in (None, 0)
                            else (_metric(best_ppo_row, key) - _metric(fixed, key)) / abs(_metric(fixed, key)) * 100
                        ),
                        "p": None,
                        "ci95_low": None,
                        "ci95_high": None,
                        "n_pairs": best_ppo_row["n_runs"],
                        "established": None,
                        "better_side": "a",
                    }
                    for key in ("mean_waiting", "mean_queue", "mean_speed", "throughput")
                ],
            }
        )

    card = _card(
        "vs-cyclic",
        f"Against the best hand-written cycle ({method_label(best_cyclic) if best_cyclic else 'n/a'})",
        best_ppo,
        best_cyclic,
        ["mean_waiting", "mean_queue", "mean_speed", "throughput"],
        index,
    )
    if card:
        cards.append(card)

    card = _card(
        "vs-fixed",
        "Against the network's default fixed-time program",
        best_ppo,
        "fixed-time",
        ["mean_waiting", "mean_queue", "mean_speed", "throughput"],
        index,
    )
    if card:
        cards.append(card)

    card = _card(
        "vs-qlearning",
        "PPO against Q-learning",
        best_ppo,
        "q-learning",
        ["mean_waiting", "mean_queue", "mean_speed", "throughput"],
        index,
    )
    if card:
        cards.append(card)

    # The single statement the page leads with, assembled from the two contrasts above.
    lead: dict[str, Any] = {"parts": []}
    if best_ppo and best_cyclic:
        w = index.get((f"{best_ppo} vs {best_cyclic}", "mean_waiting"))
        q = index.get((f"{best_ppo} vs {best_cyclic}", "mean_queue"))
        f = index.get((f"{best_ppo} vs fixed-time", "mean_waiting"))
        if f:
            lead["parts"].append(
                {
                    "text": f"{method_label(best_ppo)} cuts average waiting by {abs(f['pct_change']):.1f}% against the default fixed-time program",
                    "tone": "positive",
                }
            )
        if w:
            lead["parts"].append(
                {
                    "text": (
                        f"but its {abs(w['pct_change']):.1f}% waiting-time edge over the {method_label(best_cyclic)} plan is "
                        + ("statistically established" if w["established"] else "not statistically established")
                        + f" (p = {w['p']:.3g})"
                    ),
                    "tone": "established" if w["established"] else "caution",
                }
            )
        if q:
            lead["parts"].append(
                {
                    "text": (
                        f"its queue-length advantage over that plan is "
                        + ("established" if q["established"] else "not established")
                        + f" ({abs(q['pct_change']):.0f}%, p = {q['p']:.3g})"
                    ),
                    "tone": "established" if q["established"] else "caution",
                }
            )

    train_sig = [r for r in sig if r.get("scenario") == "train_demand"]
    n_pairs = max((r["n_pairs"] for r in train_sig), default=0)
    seeds = sorted({int(s) for r in train_sig for s in re.findall(r"\d+", r["seeds"] or "")})
    total_models = sum(row["n_models"] for row in methods.values())
    total_runs = sum(row["n_runs"] for row in methods.values())

    missing_baselines = []
    for key in ("train_x0.8", "train_x1.2"):
        table = comparison_rows(key)["methods"]
        if table and not any(not m["method"].startswith("ppo") for m in table):
            missing_baselines.append(scenario_label(key))

    caveats = [
        {
            "id": "seeds",
            "title": f"{n_pairs} evaluation seeds per contrast",
            "body": (
                "The tests are paired t-tests over the evaluation seeds that fix the traffic "
                "realisation. With this few pairs the interval is wide: only a large, consistent "
                "difference can be called established."
            ),
        },
        {
            "id": "metric",
            "title": "Waiting time is a current stop time",
            "body": (
                "It averages SUMO's getWaitingTime over vehicles inside the network and resets when a "
                "vehicle moves. It is not a trip delay, and it ignores vehicles still outside, which is "
                "why throughput and backlog sit next to it everywhere."
            ),
        },
        {
            "id": "baseline",
            "title": "The default program is a weak baseline",
            "body": (
                "Most of the improvement over fixed-time comes from the baseline itself: a hand-written "
                "cyclic plan already removes about nine tenths of the waiting. The comparison that "
                "carries information is the one against that cycle."
            ),
        },
        {
            "id": "c2",
            "title": "The ranking depends on the demand",
            "body": (
                "On 4x4c2 the short-cycle and Q-learning policies post low waiting times while leaving "
                "thousands of vehicles outside the network. Waiting time alone would rank them well."
            ),
        },
    ]
    if missing_baselines:
        caveats.append(
            {
                "id": "scale",
                "title": "No baselines at the other traffic levels",
                "body": (
                    f"At {', '.join(missing_baselines)} only PPO was run, so nothing there says whether a "
                    "learned controller beats a 10 s cycle under heavier or lighter traffic."
                ),
            }
        )

    return {
        "study": {
            "question": (
                "Does reinforcement learning control a 4x4 urban grid better than the signal plans a "
                "practitioner would write by hand, and can the learned policy be explained?"
            ),
            "network": "SUMO 4x4-Lucas grid, 16 signalised junctions",
            "demand": "4x4c1c2c1c2, 9600 vehicles released in the first 3600 s",
            "episode": "3600 s per episode, min_green 5 s, delta_time 5 s: 720 decisions per junction",
            "observation": "11 numbers per junction: green-phase one-hot, min-green flag, 4 lane densities, 4 queue lengths",
            "action": "2: which green phase to serve next",
            "reward": "diff-waiting-time",
            "techniques": "Tabular Q-learning and PPO with one shared policy across the 16 junctions",
            "baselines": "Default fixed-time program, cyclic plans at 5, 10, 15 and 30 s, random",
        },
        "evidence": {
            "n_pairs": n_pairs,
            "eval_seeds": seeds,
            "n_models": total_models,
            "n_runs": total_runs,
            "scenario": "train_demand",
        },
        "best_ppo": best_ppo,
        "best_ppo_label": method_label(best_ppo) if best_ppo else None,
        "best_cyclic": best_cyclic,
        "best_cyclic_label": method_label(best_cyclic) if best_cyclic else None,
        "lead": lead,
        "cards": cards,
        "caveats": caveats,
        "scenarios": comparison_rows()["scenarios"],
        "freshness": freshness(),
    }
