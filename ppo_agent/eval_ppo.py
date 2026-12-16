"""Evaluate a trained PPO model on the 4x4-Lucas grid with the SAME metrics as qlearning_agent/evaluate.py.

Run from the repository root, inside the project venv:
    python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo
    # generalization (demand patterns the model never trained on):
    python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo --route sumo_rl/nets/4x4-Lucas/4x4c1.rou.xml

    # demand level the model never trained on (x0.8 = 20% fewer cars, x1.2 = 20% more):
    python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo --scale 1.2

Output: ppo_agent/outputs/eval_<model name>[_<route>][_x<scale>].csv (same columns as qlearning_agent/outputs/eval_summary.csv).
"""
import argparse
import csv
import os
import sys
import time

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO_ROOT)
os.chdir(REPO_ROOT)

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102])
parser.add_argument("--seconds", type=int, default=3600)
parser.add_argument("--route", default=None,
                    help="demand file for the generalization test, e.g. sumo_rl/nets/4x4-Lucas/4x4c1.rou.xml "
                         "(default: the training demand 4x4c1c2c1c2)")
parser.add_argument("--scale", type=float, default=1.0,
                    help="traffic demand multiplier for the generalization test, e.g. 0.8 or 1.2 (SUMO --scale)")
parser.add_argument("--out", default="ppo_agent/outputs")
parser.add_argument("--libsumo", action="store_true")
args = parser.parse_args()

if args.libsumo:
    os.environ["LIBSUMO_AS_TRACI"] = "1"

import sumo_setup  # noqa: E402,F401
import numpy as np  # noqa: E402
import traffic_env  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
from sumo_rl import SumoEnvironment  # noqa: E402

os.makedirs(args.out, exist_ok=True)
model = PPO.load(args.model, device="cpu")


route_name = os.path.basename(args.route).replace(".rou.xml", "") if args.route else "4x4c1c2c1c2"


def run_episode(seed):
    # Same settings as traffic_env.make_env, but the demand file can be swapped for the generalization test.
    env = SumoEnvironment(
        net_file=traffic_env.NET_FILE,
        route_file=args.route or traffic_env.ROUTE_FILE,
        use_gui=False,
        num_seconds=args.seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=seed,
        additional_sumo_cmd=f"--scale {args.scale}" if args.scale != 1.0 else None,
    )
    obs = env.reset(seed=seed)
    obs = obs[0] if isinstance(obs, tuple) else obs
    series = []
    start = time.time()
    while True:
        ids = [ts for ts in env.ts_ids if ts in obs]
        batch = np.array([obs[ts] for ts in ids], dtype=np.float32)
        acts, _ = model.predict(batch, deterministic=True)
        actions = {ts: int(a) for ts, a in zip(ids, acts)}
        obs, rewards, dones, info = env.step(actions)
        series.append(info)
        if dones["__all__"]:
            break
    row = {
        "method": "ppo",
        "model": os.path.basename(args.model),
        "route": route_name,
        "scale": args.scale,
        "seed": seed,
        "mean_waiting": float(np.mean([i["system_mean_waiting_time"] for i in series])),
        "mean_queue": float(np.mean([i["system_total_stopped"] for i in series])),
        "mean_total_waiting": float(np.mean([i["system_total_waiting_time"] for i in series])),
        "mean_speed": float(np.mean([i["system_mean_speed"] for i in series])),
        "throughput": int(series[-1].get("system_total_arrived", 0)),
        "final_backlogged": int(series[-1].get("system_total_backlogged", 0)),
        "eval_time_s": round(time.time() - start, 1),
    }
    env.close()
    return row


rows = []
for seed in args.seeds:
    row = run_episode(seed)
    rows.append(row)
    print(row)

stem = os.path.splitext(os.path.basename(args.model))[0]  # one CSV per model, so runs never overwrite each other
suffix = (f"_{route_name}" if args.route else "") + (f"_x{args.scale}" if args.scale != 1.0 else "")
path = os.path.join(args.out, f"eval_{stem}{suffix}.csv")
with open(path, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print("\nMEAN over seeds:")
for key in ["mean_waiting", "mean_queue", "mean_speed", "throughput", "final_backlogged"]:
    print(f"  {key}: {np.mean([r[key] for r in rows]):.3f}")
print(f"Saved {path}")