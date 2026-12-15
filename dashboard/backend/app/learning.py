"""Learning curves, convergence and compute cost."""
from __future__ import annotations

from typing import Any

from . import config
from .data import clean
from .store import num, store


def _convergence() -> list[dict[str, Any]]:
    out = []
    for row in store.csv(config.M4_OUT / "convergence.csv"):
        out.append(
            {
                "run": row.get("run", ""),
                "measure": row.get("measure", ""),
                "total_agent_steps": clean(num(row.get("total_agent_steps"))),
                "agent_steps_to_90pct": clean(num(row.get("agent_steps_to_90pct"))),
                "note": row.get("note", ""),
            }
        )
    return out


def _member3_convergence() -> list[dict[str, Any]]:
    out = []
    for row in store.csv(config.M3_OUT / "convergence_summary.csv"):
        out.append(
            {
                "run": row.get("run", ""),
                "total_timesteps": clean(num(row.get("total_timesteps"))),
                "first_ep_rew": clean(num(row.get("first_ep_rew"))),
                "final_ep_rew_last10": clean(num(row.get("final_ep_rew_last10"))),
                "best_ep_rew": clean(num(row.get("best_ep_rew"))),
                "steps_to_90pct": row.get("timesteps_to_90pct_of_improvement", ""),
            }
        )
    return out


def _ppo_curves() -> list[dict[str, Any]]:
    curves = []
    for path in sorted(config.M3_OUT.glob("progress_*.csv")):
        points = []
        for row in store.csv(path):
            steps = num(row.get("timesteps"))
            value = num(row.get("ep_rew_mean"))
            if steps is None or value is None:
                continue
            points.append(
                {
                    "timesteps": steps,
                    "ep_rew_mean": value,
                    "elapsed_s": clean(num(row.get("elapsed_s"))),
                }
            )
        route = ""
        for row in store.csv(path):
            if row.get("route"):
                route = row["route"]
                break
        curves.append(
            {
                "run": path.stem.replace("progress_", ""),
                "route": route,
                "points": points,
                "first": points[0]["ep_rew_mean"] if points else None,
                "last": points[-1]["ep_rew_mean"] if points else None,
            }
        )
    return curves


def _q_learning() -> list[dict[str, Any]]:
    out = []
    for row in store.csv(config.M2_OUT / "training_log.csv"):
        out.append(
            {
                "episode": clean(num(row.get("episode"))),
                "mean_waiting_time": clean(num(row.get("mean_waiting_time"))),
                "total_reward": clean(num(row.get("total_reward"))),
                "mean_total_stopped": clean(num(row.get("mean_total_stopped"))),
                "epsilon": clean(num(row.get("epsilon"))),
                "average_qtable_size": clean(num(row.get("average_qtable_size"))),
                "final_arrived": clean(num(row.get("final_arrived"))),
            }
        )
    return out


def _training_time() -> list[dict[str, Any]]:
    body = store.text(config.M3_OUT / "training_time.txt") or ""
    out = []
    for line in body.splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        fields: dict[str, str] = {}
        for part in line.split(","):
            if "=" in part:
                key, value = part.split("=", 1)
                fields[key.strip()] = value.strip()
        out.append(
            {
                "tag": fields.get("tag", "smoke test"),
                "timesteps": clean(num(fields.get("timesteps"))),
                "train_time_s": clean(num(fields.get("train_time_s"))),
                "seed": fields.get("seed"),
                "lr": fields.get("lr"),
                "n_steps": fields.get("n_steps"),
                "routes": fields.get("routes", ""),
                "tagged": "tag" in fields,
            }
        )
    return out


def learning() -> dict[str, Any]:
    return {
        "convergence": _convergence(),
        "member3_convergence": _member3_convergence(),
        "ppo_curves": _ppo_curves(),
        "q_learning": _q_learning(),
        "training_time": _training_time(),
    }


def _raw_or_missing(raw: str | None, parsed: float | None) -> str:
    """Keep the file's own wording, but never show a bare NaN to a reader."""
    if parsed is not None:
        return raw or ""
    text = (raw or "").strip()
    if text == "" or text.lower() in {"nan", "n/a", "none"}:
        return "not recorded"
    return text


def cost() -> dict[str, Any]:
    rows = []
    for row in store.csv(config.M4_OUT / "compute_cost.csv"):
        training_time = clean(num(row.get("training_time_s")))
        eval_time = clean(num(row.get("eval_time_per_episode_s")))
        rows.append(
            {
                "technique": row.get("technique", ""),
                "model": row.get("model", ""),
                "training_agent_steps": clean(num(row.get("training_agent_steps"))),
                "training_time_s": training_time,
                "training_time_raw": _raw_or_missing(row.get("training_time_s"), training_time),
                "eval_time_per_episode_s": eval_time,
                "eval_time_raw": _raw_or_missing(row.get("eval_time_per_episode_s"), eval_time),
            }
        )
    return {"rows": rows}
