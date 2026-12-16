"""One evaluation script for every technique, with the same settings.

This is the script the project plan asks for (role 6): it runs fixed-time,
a cyclic baseline, Q-learning and PPO on the SAME network, the SAME demand
file, the SAME episode length and the SAME random seeds, and writes one CSV
so the numbers can be compared directly.

It only simulates. Nothing is trained here: Q-learning reads its saved Q-tables
(qlearning_agent/outputs/q_tables.pkl) and PPO reads a saved model (ppo_agent/models/*.zip).

Run from the repository root:

    python evaluate_all.py --libsumo                      # all methods, seeds 100-102
    python evaluate_all.py --libsumo --methods ppo --seeds 100
    python evaluate_all.py --libsumo --seconds 900 --out results/short

Outputs (default folder results/):
    comparison_long.csv     one row per (method, seed)
    comparison_summary.csv  mean and standard deviation per method
    run_manifest.json       exact settings, model files and their checksums
"""
import argparse
import csv
import hashlib
import json
import os
import pickle
import platform
import sys
import time

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(REPO_ROOT)
sys.path.insert(0, REPO_ROOT)

parser = argparse.ArgumentParser()
parser.add_argument("--methods", nargs="+", default=["fixed-time", "cyclic-10s", "q-learning", "ppo"],
                    choices=["fixed-time", "cyclic-5s", "cyclic-10s", "cyclic-15s", "cyclic-30s", "random",
                             "q-learning", "ppo"])
parser.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102],
                    help="evaluation seeds (the same seeds are used for every method)")
parser.add_argument("--seconds", type=int, default=3600, help="simulated seconds per episode")
parser.add_argument("--route", default=None, help="demand file (default: the training demand 4x4c1c2c1c2)")
parser.add_argument("--q-table", default="qlearning_agent/outputs/q_tables.pkl")
parser.add_argument("--model", default="ppo_agent/models/ppo_4x4_300000_s1.zip")
parser.add_argument("--out", default="results")
parser.add_argument("--libsumo", action="store_true", help="run SUMO inside the process (faster, no GUI)")
args = parser.parse_args()

if args.libsumo:
    os.environ["LIBSUMO_AS_TRACI"] = "1"

import numpy as np  # noqa: E402

import sumo_setup  # noqa: E402,F401  (sets SUMO_HOME)
import traffic_env  # noqa: E402
from sumo_rl import SumoEnvironment  # noqa: E402


def make_env(fixed_ts, seed, route):
    # Identical environment settings for every method: same net, route, horizon,
    # min green 5 s, 5 s decision step. Only the controller changes.
    return SumoEnvironment(
        net_file=traffic_env.NET_FILE,
        route_file=route,
        use_gui=False,
        num_seconds=args.seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=seed,
        fixed_ts=fixed_ts,
        add_system_info=True,
        add_per_agent_info=False,
        sumo_warnings=False,
        additional_sumo_cmd="--no-step-log true",
    )


def hold_steps(method, delta_time):
    # "cyclic-30s" means: switch phase every 30 simulated seconds.
    return max(1, int(method.split("-")[1].rstrip("s")) // delta_time)


def cyclic_actions(env, obs, method, counters):
    # Round-robin over the green phases, each phase held for the same time.
    # This is a hand-written baseline, not the network's own fixed program.
    actions = {}
    steps = hold_steps(method, env.delta_time)
    for ts in env.ts_ids:
        if ts not in obs:
            continue
        phases = env.traffic_signals[ts].num_green_phases
        current = int(np.argmax(obs[ts][:phases]))
        counters[ts] += 1
        if counters[ts] >= steps:
            actions[ts] = (current + 1) % phases
            counters[ts] = 0
        else:
            actions[ts] = current
    return actions


def qlearning_actions(env, obs, q_tables):
    # Reuse role 2's state encoding and greedy rule, so this script and qlearning_agent
    # evaluate exactly the same policy.
    from qlearning_agent.common import encode_state, greedy_action
    actions = {}
    for ts in env.ts_ids:
        if ts not in obs:
            continue
        state = encode_state(env, obs[ts], ts)
        phases = env.traffic_signals[ts].num_green_phases
        current = int(np.argmax(obs[ts][:phases]))
        action, _fallback = greedy_action(q_tables[ts], state, env.action_spaces(ts), current)
        actions[ts] = action
    return actions


def ppo_actions(env, obs, model):
    actions = {}
    for ts in env.ts_ids:
        if ts not in obs:
            continue
        value = model.predict(np.asarray(obs[ts], dtype=np.float32), deterministic=True)[0]
        actions[ts] = int(np.asarray(value).reshape(-1)[0])
    return actions


def run_episode(method, seed, route, q_tables=None, model=None):
    env = make_env(fixed_ts=(method == "fixed-time"), seed=seed, route=route)
    obs = env.reset(seed=seed)
    if isinstance(obs, tuple):
        obs = obs[0]
    counters = {ts: 0 for ts in env.ts_ids}

    waiting, queue, speed = [], [], []
    while True:
        if method == "fixed-time":
            obs, _rewards, dones, info = env.step(None)
        elif method == "random":
            obs, _rewards, dones, info = env.step({ts: env.action_spaces(ts).sample() for ts in env.ts_ids})
        elif method.startswith("cyclic"):
            obs, _rewards, dones, info = env.step(cyclic_actions(env, obs, method, counters))
        elif method == "q-learning":
            obs, _rewards, dones, info = env.step(qlearning_actions(env, obs, q_tables))
        else:
            obs, _rewards, dones, info = env.step(ppo_actions(env, obs, model))

        waiting.append(info["system_mean_waiting_time"])
        queue.append(info["system_total_stopped"])
        speed.append(info["system_mean_speed"])
        if dones["__all__"]:
            break

    row = {
        "method": method,
        "seed": seed,
        "route": os.path.basename(route),
        "seconds": args.seconds,
        "mean_waiting": round(float(np.mean(waiting)), 4),
        "mean_queue": round(float(np.mean(queue)), 4),
        "mean_speed": round(float(np.mean(speed)), 4),
        "throughput": int(info.get("system_total_arrived", 0)),
        "final_backlogged": int(info.get("system_total_halting", 0) or 0),
    }
    env.close()
    return row


def sha256_of(path):
    # A checksum proves which model file produced the numbers.
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    route = args.route or traffic_env.ROUTE_FILE
    if not os.path.exists(route):
        raise SystemExit("route file not found: " + route)
    os.makedirs(args.out, exist_ok=True)

    q_tables = None
    if "q-learning" in args.methods:
        if not os.path.exists(args.q_table):
            raise SystemExit("Q-table not found: " + args.q_table + " (run qlearning_agent/run_all.py first)")
        with open(args.q_table, "rb") as handle:
            q_tables = pickle.load(handle)

    model = None
    if "ppo" in args.methods:
        if not os.path.exists(args.model):
            raise SystemExit("model not found: " + args.model)
        from stable_baselines3 import PPO
        model = PPO.load(args.model, device="cpu")

    rows = []
    started = time.time()
    for method in args.methods:
        for seed in args.seeds:
            t0 = time.time()
            row = run_episode(method, seed, route, q_tables=q_tables, model=model)
            row["seconds_of_wall_clock"] = round(time.time() - t0, 2)
            rows.append(row)
            print("{:<12} seed {:<4} waiting {:>7} queue {:>7} throughput {:>6}".format(
                row["method"], row["seed"], row["mean_waiting"], row["mean_queue"], row["throughput"]), flush=True)

    long_path = os.path.join(args.out, "comparison_long.csv")
    with open(long_path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Mean and standard deviation per method, from the same rows.
    summary = []
    for method in args.methods:
        part = [r for r in rows if r["method"] == method]
        summary.append({
            "method": method,
            "n_seeds": len(part),
            "mean_waiting": round(float(np.mean([r["mean_waiting"] for r in part])), 4),
            "std_waiting": round(float(np.std([r["mean_waiting"] for r in part])), 4),
            "mean_queue": round(float(np.mean([r["mean_queue"] for r in part])), 4),
            "std_queue": round(float(np.std([r["mean_queue"] for r in part])), 4),
            "mean_speed": round(float(np.mean([r["mean_speed"] for r in part])), 4),
            "mean_throughput": round(float(np.mean([r["throughput"] for r in part])), 1),
        })
    summary_path = os.path.join(args.out, "comparison_summary.csv")
    with open(summary_path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    manifest = {
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "network": traffic_env.NET_FILE,
        "route": route,
        "seconds": args.seconds,
        "seeds": args.seeds,
        "methods": args.methods,
        "q_table": args.q_table if q_tables is not None else None,
        "q_table_sha256": sha256_of(args.q_table) if q_tables is not None else None,
        "model": args.model if model is not None else None,
        "model_sha256": sha256_of(args.model) if model is not None else None,
        "python": platform.python_version(),
        "libsumo": bool(args.libsumo),
        "wall_clock_seconds": round(time.time() - started, 1),
        "note": "Metrics are episode means from the same simulation settings for every method. "
                "Training reward is not comparable across methods and is not reported here.",
    }
    with open(os.path.join(args.out, "run_manifest.json"), "w") as handle:
        json.dump(manifest, handle, indent=2)

    print("\nwritten to", args.out)
    print(" ", long_path)
    print(" ", summary_path)


if __name__ == "__main__":
    main()
