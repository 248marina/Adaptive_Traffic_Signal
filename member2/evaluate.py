import csv
import os
import pickle

import sumo_setup

import numpy as np

import member2.config as config
from member2.common import make_env, greedy_action


def run_episode(method, seed, q_tables=None):
    env = make_env(fixed_ts=(method == "fixed-time"),
                   seed=seed, num_seconds=config.EPISODE_SECONDS)
    reset = env.reset(seed=seed)
    obs = reset[0] if isinstance(reset, tuple) else reset
    timeseries = []
    fallback_count = 0
    decision_count = 0
    decisions = []
    while True:
        if method == "fixed-time":
            actions = None
            next_obs, rewards, dones, info = env.step(None)
        elif method == "random":
            actions = {ts: env.action_spaces(ts).sample() for ts in env.ts_ids}
            next_obs, rewards, dones, info = env.step(actions)
        else:
            actions = {}
            for ts in env.ts_ids:
                if ts not in obs:
                    continue
                state = env.encode(obs[ts], ts)
                current_phase = int(np.argmax(obs[ts][:env.traffic_signals[ts].num_green_phases]))
                action, fallback = greedy_action(
                    q_tables[ts], state, env.action_spaces(ts), current_phase
                )
                fallback_count += int(fallback)
                decision_count += 1
                seen = state in q_tables[ts]
                q_values = q_tables[ts].get(state, [0.0] * env.action_spaces(ts).n)
                row = {
                    "agent": ts,
                    "seed": seed,
                    "sim_time": env.sim_step,
                    "current_phase": current_phase,
                    "action": action,
                    "requested_change": int(action != current_phase),
                    "state_seen": int(seen),
                }
                for index, value in enumerate(state):
                    row["state_" + str(index)] = value
                for index, value in enumerate(q_values):
                    row["q_" + str(index)] = value
                decisions.append(row)
                actions[ts] = action
            next_obs, rewards, dones, info = env.step(actions)
        timeseries.append({
            "sim_time": env.sim_step,
            "system_total_stopped": info.get("system_total_stopped", 0),
            "system_mean_waiting_time": info.get("system_mean_waiting_time", 0.0),
            "system_mean_speed": info.get("system_mean_speed", 0.0),
        })
        obs = next_obs
        if dones["__all__"]:
            break
    summary = {
        "mean_waiting": float(np.mean([row["system_mean_waiting_time"] for row in timeseries])) if timeseries else 0.0,
        "mean_queue": float(np.mean([row["system_total_stopped"] for row in timeseries])) if timeseries else 0.0,
        "mean_speed": float(np.mean([row["system_mean_speed"] for row in timeseries])) if timeseries else 0.0,
        "throughput": int(info.get("system_total_arrived", 0)),
        "final_backlogged": int(info.get("system_total_backlogged", 0)),
    }
    env.close()
    return summary, timeseries, decisions, fallback_count, decision_count


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    q_tables = None
    q_path = os.path.join(config.OUTPUT_DIR, "q_tables.pkl")
    if os.path.exists(q_path):
        with open(q_path, "rb") as handle:
            q_tables = pickle.load(handle)
    if q_tables is None:
        raise RuntimeError("q_tables.pkl not found; run train_qlearning first")

    summary_rows = []
    timeseries_rows = []
    all_decisions = []
    fallback_count = 0
    decision_count = 0
    for method in ["fixed-time", "random", "q-learning"]:
        for seed in config.EVAL_SEEDS:
            if method == "q-learning":
                summary, series, decisions, fallbacks, count = run_episode(
                    method, seed, q_tables
                )
                fallback_count += fallbacks
                decision_count += count
                all_decisions.extend(decisions)
            else:
                summary, series, decisions, fallbacks, count = run_episode(method, seed)
            summary_rows.append({
                "method": method,
                "seed": seed,
                "mean_waiting": summary["mean_waiting"],
                "mean_queue": summary["mean_queue"],
                "mean_speed": summary["mean_speed"],
                "throughput": summary["throughput"],
                "final_backlogged": summary["final_backlogged"],
            })
            for row in series:
                timeseries_rows.append({
                    "method": method,
                    "seed": seed,
                    "sim_time": row["sim_time"],
                    "system_total_stopped": row["system_total_stopped"],
                    "system_mean_waiting_time": row["system_mean_waiting_time"],
                })

    with open(os.path.join(config.OUTPUT_DIR, "eval_summary.csv"), "w",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "method", "seed", "mean_waiting", "mean_queue", "mean_speed",
            "throughput", "final_backlogged",
        ])
        writer.writeheader()
        writer.writerows(summary_rows)
    with open(os.path.join(config.OUTPUT_DIR, "eval_timeseries.csv"), "w",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "method", "seed", "sim_time", "system_total_stopped",
            "system_mean_waiting_time",
        ])
        writer.writeheader()
        writer.writerows(timeseries_rows)
    if all_decisions:
        fieldnames = list(all_decisions[0].keys())
        with open(os.path.join(config.OUTPUT_DIR, "decision_log.csv"), "w",
                  newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_decisions)

    import pandas as pd
    frame = pd.DataFrame(summary_rows)
    print(frame.groupby("method")[[
        "mean_waiting", "mean_queue", "throughput"
    ]].agg(["mean", "std"]).to_string())
    fixed_wait = frame.loc[frame.method == "fixed-time", "mean_waiting"].mean()
    q_wait = frame.loc[frame.method == "q-learning", "mean_waiting"].mean()
    percent = ((q_wait - fixed_wait) / fixed_wait * 100.0) if fixed_wait else 0.0
    print("q-learning percent change vs fixed-time waiting:", round(percent, 2), "%")
    share = fallback_count / decision_count if decision_count else 0.0
    print("greedy unseen-state fallback share:", round(share, 4))


if __name__ == "__main__":
    main()
