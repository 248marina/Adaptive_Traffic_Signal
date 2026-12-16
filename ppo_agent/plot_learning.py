"""Plot PPO learning curves from ppo_agent/outputs/progress_*.csv (convergence analysis).

Run from the repository root, inside the project venv:
    pip install matplotlib        # once
    python -m ppo_agent.plot_learning

Output (ppo_agent/outputs):
    learning_curves_single.png     runs trained on one demand pattern
    learning_curves_multi.png      runs trained on 3 demand patterns in turn (colored by the pattern in use)
    convergence_summary.csv        one row per run: start / final reward, timesteps to converge

ep_rew_mean = mean reward of the last 100 finished episodes (one episode = one traffic light for one
3600 s simulation). Reward is negative, so HIGHER (closer to 0) is BETTER.
Rewards of different demand patterns are NOT comparable with each other (busier pattern = lower reward),
so compare the multi-demand models with the single-demand ones using the evaluation metrics instead.
Also, ep_rew_mean averages the last 100 episode records (about 70k timesteps), which is longer than one
50k-timestep chunk, so in the multi-demand plot the curve lags behind each switch of demand pattern.
"""
import csv
import glob
import os
import re
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO_ROOT)

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import numpy as np  # noqa: E402

OUT = "ppo_agent/outputs"
files = sorted(glob.glob(os.path.join(OUT, "progress_*.csv")))
if not files:
    sys.exit("No progress_*.csv found in ppo_agent/outputs. Train with the new train_ppo.py first.")


def load(path):
    rows = list(csv.DictReader(open(path)))
    xs, ys, routes = [], [], []
    for r in rows:
        try:
            y = float(r["ep_rew_mean"])
        except (KeyError, ValueError):
            continue
        if np.isnan(y):
            continue  # no finished episode yet
        xs.append(int(r["timesteps"]))
        ys.append(y)
        routes.append(r.get("route", ""))
    return np.array(xs), np.array(ys), routes


def convergence_point(xs, ys, frac=0.9):
    """First timestep where the curve has covered `frac` of the total improvement (start -> final)."""
    if len(ys) < 3:
        return None
    start, final = ys[0], float(np.mean(ys[-10:]))
    if final <= start:
        return None  # never improved
    target = start + frac * (final - start)
    return int(xs[np.argmax(ys >= target)])


def seed_of(name):
    m = re.search(r"_s(\d+)", name)
    return m.group(1) if m else "?"


runs = []
for path in files:
    name = os.path.basename(path)[len("progress_"):-len(".csv")]
    xs, ys, routes = load(path)
    if len(xs) < 3:
        continue  # skip smoke tests
    runs.append((name, xs, ys, routes))

single = [r for r in runs if "multi" not in r[0]]
multi = [r for r in runs if "multi" in r[0]]

# ---------- single-demand runs ----------
if single:
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = {}
    for name, xs, ys, _ in single:
        total = int(xs[-1])
        color = colors.setdefault(seed_of(name), f"C{len(colors)}")
        short = total <= 320000
        # the 300k runs are the first half of the 600k runs of the same seed, so draw them
        # thick and faint underneath, and the 600k runs thin on top, to keep both visible
        ax.plot(xs, ys, color=color, linewidth=5 if short else 1.6, alpha=0.35 if short else 1.0,
                label=f"{name}" + (" (300k model)" if short else ""))
    ax.axvline(300000, color="gray", linestyle="--", alpha=0.5)
    ax.text(300000, ax.get_ylim()[0], " 300k", color="gray", va="bottom", fontsize=8)
    ax.set_xlabel("Training timesteps (1 env step = 16 timesteps)")
    ax.set_ylabel("Mean episode reward (higher = better)")
    ax.set_title("PPO learning curves - one demand pattern, shared policy")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "learning_curves_single.png"), dpi=150)
    plt.close(fig)

# ---------- multi-demand runs ----------
if multi:
    fig, ax = plt.subplots(figsize=(10, 6))
    route_names = sorted({r for _, _, _, routes in multi for r in routes})
    route_color = {r: f"C{i}" for i, r in enumerate(route_names)}
    styles = ["-", "--", ":"]
    for k, (name, xs, ys, routes) in enumerate(multi):
        start = 0
        for i in range(1, len(routes) + 1):
            if i == len(routes) or routes[i] != routes[start]:
                end = min(i, len(routes) - 1)  # include next point so segments touch
                ax.plot(xs[start:end + 1], ys[start:end + 1], color=route_color[routes[start]],
                        linestyle=styles[k % len(styles)], linewidth=1.8)
                start = i
    handles = [Line2D([0], [0], color=route_color[r], linewidth=2, label=f"training demand: {r}")
               for r in route_names]
    handles += [Line2D([0], [0], color="black", linestyle=styles[k % len(styles)], label=name)
                for k, (name, _, _, _) in enumerate(multi)]
    ax.set_xlabel("Training timesteps (1 env step = 16 timesteps)")
    ax.set_ylabel("Mean episode reward (higher = better)")
    ax.set_title("PPO learning curves - 3 demand patterns in turn, shared policy")
    ax.grid(alpha=0.3)
    ax.legend(handles=handles, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "learning_curves_multi.png"), dpi=150)
    plt.close(fig)

# ---------- convergence table ----------
summary = []
for name, xs, ys, _ in runs:
    summary.append({
        "run": name,
        "total_timesteps": int(xs[-1]),
        "first_ep_rew": round(float(ys[0]), 3),
        "final_ep_rew_last10": round(float(np.mean(ys[-10:])), 3),
        "best_ep_rew": round(float(np.max(ys)), 3),
        # not meaningful for multi-demand runs: the demand (and so the reward level) keeps changing
        "timesteps_to_90pct_of_improvement": "n/a (demand changes)" if "multi" in name else convergence_point(xs, ys),
    })
with open(os.path.join(OUT, "convergence_summary.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
    writer.writeheader()
    writer.writerows(summary)

print(f"Plotted {len(single)} single-demand and {len(multi)} multi-demand runs -> {OUT}/")
for row in summary:
    print(row)