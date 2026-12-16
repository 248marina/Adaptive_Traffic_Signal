"""Member 4: convergence and compute-cost comparison of Q-learning (qlearning_agent) and PPO (ppo_agent).

Reads only existing files; runs no simulation.
    python comparison_analysis/convergence_and_cost.py

Outputs (comparison_analysis/outputs/):
    convergence.csv       agent-steps needed to reach 90% of the total improvement, per run
    compute_cost.csv      training time and evaluation time per technique
    fig6_convergence.png  learning curves on a common x axis (agent-steps)

Why not overlay the rewards: Q-learning logs the SUM of rewards per episode and PPO logs the
mean reward per step, so the two numbers are on different scales. The common x axis is
agent-steps (one decision of one traffic light): 1 episode = 720 steps x 16 lights = 11520.
The common y quantity is the share of the total improvement already achieved (0 = start of
training, 1 = level of the last 10 points), using the same rule as ppo_agent/plot_learning.py.
"""
import csv
import glob
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
M2 = os.path.join(ROOT, "qlearning_agent", "outputs")
M3 = os.path.join(ROOT, "ppo_agent", "outputs")
OUT = os.path.join(ROOT, "comparison_analysis", "outputs")
AGENT_STEPS_PER_EPISODE = 720 * 16


def share_of_improvement(ys):
    """0 at the start, 1 at the mean of the last 10 points (ys: higher is better)."""
    start, final = ys[0], float(np.mean(ys[-10:]))
    return (ys - start) / (final - start) if final > start else None


def steps_to_90(xs, ys):
    share = share_of_improvement(ys)
    if share is None:
        return None
    return int(xs[np.argmax(share >= 0.9)])


curves, rows = [], []

# Q-learning: higher-is-better quantity = -mean waiting time of the training episode.
q = pd.read_csv(os.path.join(M2, "training_log.csv"))
qx = q["episode"].to_numpy() * AGENT_STEPS_PER_EPISODE
qy = -q["mean_waiting_time"].to_numpy()
curves.append(("Q-learning (waiting time)", qx, share_of_improvement(qy), "#e8590c"))
rows.append({"run": "q-learning", "measure": "-mean waiting time per training episode",
             "total_agent_steps": int(qx[-1]), "agent_steps_to_90pct": steps_to_90(qx, qy),
             "note": "epsilon-greedy exploration is still on during these episodes"})

# PPO: ep_rew_mean from ppo_agent's progress files (single-demand runs only; multi-demand
# curves change demand every chunk, so "share of improvement" is not defined for them).
for path in sorted(glob.glob(os.path.join(M3, "progress_*.csv"))):
    tag = re.sub(r"^progress_|\.csv$", "", os.path.basename(path))
    if "multi" in tag:
        continue
    d = pd.read_csv(path).dropna(subset=["ep_rew_mean"])
    if len(d) < 12:
        continue
    x, y = d["timesteps"].to_numpy(), d["ep_rew_mean"].to_numpy()
    seed = tag.rsplit("_s", 1)[-1]
    budget = "300k" if tag.startswith("300000") else "600k"
    curves.append(("PPO %s, seed %s" % (budget, seed), x, share_of_improvement(y),
                   "#0b7a5a" if "300000" in tag else "#74c69d"))
    rows.append({"run": "ppo_" + tag, "measure": "mean episode reward (ep_rew_mean)",
                 "total_agent_steps": int(x[-1]), "agent_steps_to_90pct": steps_to_90(x, y),
                 "note": ""})

with open(os.path.join(OUT, "convergence.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

fig, ax = plt.subplots(figsize=(9, 4.8))
for label, x, share, color in curves:
    if share is None:
        continue
    lw = 2.6 if label.startswith("Q") else 1.4
    ax.plot(x, share, label=label, color=color, lw=lw)
ax.axhline(0.9, color="grey", ls="--", lw=0.8)
ax.text(ax.get_xlim()[1] * 0.99, 0.91, "90% of improvement", ha="right", fontsize=8, color="grey")
ax.set_xlabel("agent-steps (one decision of one traffic light)")
ax.set_ylabel("share of total improvement reached")
ax.set_title("Convergence on the training demand: Q-learning vs PPO", loc="left", fontsize=12.5)
ax.set_ylim(-0.2, 1.3)
ax.legend(fontsize=8, frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.015, "Sources: qlearning_agent/outputs/training_log.csv, ppo_agent/outputs/progress_*.csv. "
         "Single-demand PPO runs only.\nThe y axis is the share of each run's own improvement, so the "
         "curves are comparable in shape, not in reward value.", fontsize=7, color="grey")
fig.tight_layout(rect=(0, 0.10, 1, 1))
fig.savefig(os.path.join(OUT, "fig6_convergence.png"), dpi=200)

# ---- compute cost ----
cost = []
train_time = {}
with open(os.path.join(M3, "training_time.txt")) as f:
    for line in f:
        kv = dict(p.split("=", 1) for p in line.strip().split(",") if "=" in p)
        if "tag" in kv:
            train_time[kv["tag"]] = (int(kv["timesteps"]), float(kv["train_time_s"]))
        elif kv.get("timesteps") == "300000" and kv.get("seed") == "42":
            # first full run (training seed 42, model ppo_4x4_300000): its line has no tag
            train_time["300000"] = (300000, float(kv["train_time_s"]))
        # the other untagged lines are 5000-step smoke tests
eval_time = {}
for path in glob.glob(os.path.join(M3, "eval_ppo_4x4_*.csv")):
    d = pd.read_csv(path)
    if "route" in d and (~d["route"].isin(["4x4c1c2c1c2", "4x4c1c2"])).any():
        continue   # 4x4c1c2 releases the same 9600 vehicles in 3600 s (check_route_files.py)
    if "scale" in d and (d["scale"] != 1.0).any():
        continue
    model = d["model"].iloc[0].replace(".zip", "").replace("ppo_4x4_", "")
    eval_time[model] = float(d["eval_time_s"].mean())
# The first full run (model ppo_4x4_300000, training seed 42) was evaluated into
# eval_summary_ppo.csv, which has no model column, so the glob above never sees it.
# Its evaluation wall time is recorded there and belongs in the table like the others.
summary = os.path.join(M3, "eval_summary_ppo.csv")
if os.path.exists(summary) and "300000" not in eval_time:
    eval_time["300000"] = float(pd.read_csv(summary)["eval_time_s"].mean())
cost.append({"technique": "Q-learning", "model": "q_tables.pkl", "training_agent_steps": 40 * AGENT_STEPS_PER_EPISODE,
             "training_time_s": "not recorded", "eval_time_per_episode_s": "not recorded"})
for tag, (steps, secs) in sorted(train_time.items()):
    cost.append({"technique": "PPO", "model": "ppo_4x4_" + tag, "training_agent_steps": steps,
                 "training_time_s": secs,
                 "eval_time_per_episode_s": round(eval_time.get(tag, float("nan")), 1)})
with open(os.path.join(OUT, "compute_cost.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cost[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(cost)

print(pd.DataFrame(rows).to_string(index=False))
print()
print(pd.DataFrame(cost).to_string(index=False))
