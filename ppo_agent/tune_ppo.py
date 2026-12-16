"""Bounded PPO hyperparameter comparison (Phase 3, role 3).

A short, honest comparison - not a full sweep and not a replacement for the committed
300k/600k runs. Two learning rates, a few thousand timesteps each, then one evaluation
episode on a held-out seed, so the effect of the learning rate is measured instead of
assumed.

    python -m ppo_agent.tune_ppo

Output: ppo_agent/outputs/tuning_ppo.csv and models tagged tune_*.

Note: the tuning runs deliberately do NOT stay in ppo_agent/outputs/training_time.txt. That file is
member 4's source for the committed compute-cost table, and its verifier requires every tagged run
to appear there. The tuning wall times are recorded in tuning_ppo.csv instead, so the team's cost
table keeps describing exactly the runs it was built from.
"""
import csv
import os
import subprocess
import sys
import time

import qlearning_agent.config  # noqa: F401  (keeps the working directory logic in one place)

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO_ROOT)

CONFIGS = [
    {"lr": 3e-4, "timesteps": 6000, "seconds": 600, "tag": "tune_lr3e4"},
    {"lr": 1e-3, "timesteps": 6000, "seconds": 600, "tag": "tune_lr1e3"},
]
OUT = "ppo_agent/outputs/tuning_ppo.csv"


def run(command):
    print("running:", " ".join(command), flush=True)
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-800:])
    return result.returncode == 0


def main():
    os.makedirs("ppo_agent/outputs", exist_ok=True)
    rows = []
    for config in CONFIGS:
        started = time.time()
        trained = run([sys.executable, "-m", "ppo_agent.train_ppo", "--timesteps", str(config["timesteps"]),
                       "--seconds", str(config["seconds"]), "--lr", str(config["lr"]),
                       "--tag", config["tag"], "--libsumo"])
        model = "ppo_agent/models/ppo_4x4_%s.zip" % config["tag"]
        evaluated = trained and run([sys.executable, "-m", "ppo_agent.eval_ppo", "--model", model,
                                     "--seeds", "100", "--seconds", str(config["seconds"]),
                                     "--libsumo", "--out", "ppo_agent/outputs/tuning"])
        row = dict(config)
        row["model"] = model
        row["trained"] = trained
        row["evaluated"] = evaluated
        row["wall_clock_s"] = round(time.time() - started, 1)
        eval_csv = os.path.join("ppo_agent/outputs/tuning",
                                "eval_ppo_4x4_%s.csv" % config["tag"])
        if evaluated and os.path.exists(eval_csv):
            with open(eval_csv) as handle:
                first = list(csv.DictReader(handle))[0]
            row["eval_mean_waiting"] = first.get("mean_waiting", "")
            row["eval_mean_queue"] = first.get("mean_queue", "")
            row["eval_throughput"] = first.get("throughput", "")
        rows.append(row)
        print(row, flush=True)

    if rows:
        with open(OUT, "w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print("written", OUT)


if __name__ == "__main__":
    main()
