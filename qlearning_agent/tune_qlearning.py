"""Bounded Q-learning hyperparameter sweep (Phase 3, role 2).

This is a small, honest sweep, not a full grid search: a few (alpha, gamma) pairs,
three short training episodes each, evaluated greedily on one held-out seed. It exists
so the choice of alpha and gamma is at least measured instead of assumed, and it writes
its numbers down.

    python -m qlearning_agent.tune_qlearning

Output: qlearning_agent/outputs/tuning_qlearning.csv
"""
import csv
import os
import time

import numpy as np

import qlearning_agent.config as config
from qlearning_agent.common import make_env, encode_state, greedy_action

OUT = os.path.join(config.OUTPUT_DIR, "tuning_qlearning.csv")
EPISODES = 3                 # short bounded training per configuration
TRAIN_SECONDS = 600          # short horizon, so the sweep stays cheap
EVAL_SEED = 100
CONFIGS = [(0.05, 0.90), (0.05, 0.95), (0.10, 0.90), (0.10, 0.95), (0.20, 0.95)]


def train_one(alpha, gamma, seed, episodes=EPISODES):
    """Tabular Q-learning with the same state encoding and fallback as member 2."""
    env = make_env(seed=seed, num_seconds=TRAIN_SECONDS, system_info=False)
    tables = {ts: {} for ts in env.ts_ids}
    epsilon = 1.0
    for episode in range(episodes):
        obs = env.reset(seed=seed + episode)
        if isinstance(obs, tuple):
            obs = obs[0]
        while True:
            actions = {}
            for ts in env.ts_ids:
                if ts not in obs:
                    continue
                state = encode_state(env, obs[ts], ts)
                phases = env.traffic_signals[ts].num_green_phases
                current = int(np.argmax(obs[ts][:phases]))
                row = tables[ts].setdefault(state, [0.0] * env.action_spaces(ts).n)
                if np.random.random() < epsilon:
                    action = int(np.random.randint(len(row)))
                else:
                    action = int(np.argmax(row))
                actions[ts] = action
                tables[ts][state + ("_a",)] = action   # remember for the update below
            next_obs, rewards, dones, info = env.step(actions)
            # one-step Q-learning update
            for ts in env.ts_ids:
                if ts not in obs or ts not in next_obs:
                    continue
                state = encode_state(env, obs[ts], ts)
                action = tables[ts].pop(state + ("_a",), 0)
                next_state = encode_state(env, next_obs[ts], ts)
                row = tables[ts].setdefault(state, [0.0] * env.action_spaces(ts).n)
                nxt = tables[ts].get(next_state, [0.0] * env.action_spaces(ts).n)
                row[action] += alpha * (rewards[ts] + gamma * max(nxt) - row[action])
            obs = next_obs
            if dones["__all__"]:
                break
        epsilon = max(config.EPS_MIN, epsilon * 0.6)
    env.close()
    return tables


def evaluate(tables, seed=EVAL_SEED):
    """Greedy policy on a held-out seed, same metrics as the main evaluation."""
    env = make_env(seed=seed, num_seconds=TRAIN_SECONDS, system_info=True)
    obs = env.reset(seed=seed)
    if isinstance(obs, tuple):
        obs = obs[0]
    waiting, queue = [], []
    while True:
        actions = {}
        for ts in env.ts_ids:
            if ts not in obs:
                continue
            state = encode_state(env, obs[ts], ts)
            phases = env.traffic_signals[ts].num_green_phases
            current = int(np.argmax(obs[ts][:phases]))
            actions[ts], _ = greedy_action(tables[ts], state, env.action_spaces(ts), current)
        obs, _r, dones, info = env.step(actions)
        waiting.append(info["system_mean_waiting_time"])
        queue.append(info["system_total_stopped"])
        if dones["__all__"]:
            break
    env.close()
    return float(np.mean(waiting)), float(np.mean(queue))


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    rows = []
    for alpha, gamma in CONFIGS:
        started = time.time()
        tables = train_one(alpha, gamma, seed=10)
        waiting, queue = evaluate(tables)
        rows.append({
            "alpha": alpha, "gamma": gamma,
            "train_episodes": EPISODES, "train_seconds": TRAIN_SECONDS,
            "eval_seed": EVAL_SEED,
            "states_learned": sum(len(t) for t in tables.values()),
            "eval_mean_waiting": round(waiting, 4),
            "eval_mean_queue": round(queue, 2),
            "wall_clock_s": round(time.time() - started, 1),
        })
        print(rows[-1], flush=True)
    with open(OUT, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    best = min(rows, key=lambda r: r["eval_mean_waiting"])
    print("\nbest by waiting time:", best["alpha"], best["gamma"], best["eval_mean_waiting"])
    print("written", OUT)


if __name__ == "__main__":
    main()
