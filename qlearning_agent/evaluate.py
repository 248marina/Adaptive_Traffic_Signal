import csv
import os
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import qlearning_agent.config as config
from qlearning_agent.common import make_env, encode_state, greedy_action


def hold_steps_for(method, delta_time):
    # "cyclic-30s" -> switch to the next phase every 30 simulated seconds.
    seconds = int(method.split("-")[1].rstrip("s"))
    return max(1, seconds // delta_time)


def run_episode(method, seed, q_tables=None, route=None, scale=1.0):
    # route=None means the main demand file, scale=1.0 the normal traffic level.
    # Return signature is unchanged (test_checks uses it).
    env = make_env(fixed_ts=(method == "fixed-time"), seed=seed,
                   num_seconds=config.EPISODE_SECONDS, system_info=True, route_file=route,
                   scale=scale)
    obs = env.reset(seed=seed)
    if method == "random":
        # The evaluation seed must also drive the random controller, otherwise a rerun draws
        # different actions and the row cannot be reproduced. reset(seed=...) seeds the
        # environment, not the action-space samplers, so they are seeded here, one stream per
        # junction so the 16 lights do not all draw the same sequence.
        for index, ts in enumerate(env.ts_ids):
            env.action_spaces(ts).seed(seed * 100 + index)
    timeseries = []
    decisions = []
    fallback_count = 0
    decision_count = 0
    is_cyclic = method.startswith("cyclic")
    hold_steps = hold_steps_for(method, env.delta_time) if is_cyclic else 0
    counters = {ts: 0 for ts in env.ts_ids}
    while True:
        if method == "fixed-time":
            next_obs, rewards, dones, info = env.step(None)
        elif method == "random":
            actions = {ts: env.action_spaces(ts).sample() for ts in env.ts_ids}
            next_obs, rewards, dones, info = env.step(actions)
        elif is_cyclic:
            # Tuned fixed-time baseline: same green time for every phase, round-robin.
            actions = {}
            for ts in env.ts_ids:
                if ts not in obs:
                    continue
                phase_count = env.traffic_signals[ts].num_green_phases
                current_phase = int(np.argmax(obs[ts][:phase_count]))
                counters[ts] += 1
                if counters[ts] >= hold_steps:
                    actions[ts] = (current_phase + 1) % phase_count
                    counters[ts] = 0
                else:
                    actions[ts] = current_phase
            next_obs, rewards, dones, info = env.step(actions)
        else:
            actions = {}
            for ts in env.ts_ids:
                if ts not in obs:
                    continue
                state = encode_state(env, obs[ts], ts)
                current_phase = int(np.argmax(obs[ts][:env.traffic_signals[ts].num_green_phases]))
                action, fallback = greedy_action(q_tables[ts], state, env.action_spaces(ts), current_phase)
                fallback_count += int(fallback)
                decision_count += 1
                q_values = q_tables[ts].get(state, [0.0] * env.action_spaces(ts).n)
                row = {
                    "agent": ts, "seed": seed, "sim_time": env.sim_step,
                    "current_phase": current_phase, "action": action,
                    "requested_change": int(action != current_phase),
                    "state_seen": int(not fallback),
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
            "system_total_waiting_time": info.get("system_total_waiting_time", 0.0),
            "system_mean_speed": info.get("system_mean_speed", 0.0),
        })
        obs = next_obs
        if dones["__all__"]:
            break
    summary = {
        "mean_waiting": float(np.mean([r["system_mean_waiting_time"] for r in timeseries])),
        "mean_queue": float(np.mean([r["system_total_stopped"] for r in timeseries])),
        "mean_total_waiting": float(np.mean([r["system_total_waiting_time"] for r in timeseries])),
        "mean_speed": float(np.mean([r["system_mean_speed"] for r in timeseries])),
        "throughput": int(info.get("system_total_arrived", 0)),
        "final_backlogged": int(info.get("system_total_backlogged", 0)),
    }
    env.close()
    return summary, timeseries, decisions, fallback_count, decision_count


def run_job(job):
    # One (method, seed, route, scale) run. Top-level function so worker processes can call it.
    method, seed, q_tables, route, scale = job
    return (method, seed, route, scale) + run_episode(method, seed, q_tables, route, scale)


def route_name(route):
    return os.path.basename(route).replace(".rou.xml", "")


def write_csv(name, fieldnames, rows):
    with open(os.path.join(config.OUTPUT_DIR, name), "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    q_path = os.path.join(config.OUTPUT_DIR, "q_tables.pkl")
    if not os.path.exists(q_path):
        raise RuntimeError("q_tables.pkl not found; run train_qlearning first")
    with open(q_path, "rb") as handle:
        q_tables = pickle.load(handle)

    def tables_for(method):
        return q_tables if method == "q-learning" else None

    jobs = []
    # 1) Training demand, every method, every evaluation seed.
    for method in config.MAIN_METHODS:
        for seed in config.EVAL_SEEDS:
            jobs.append((method, seed, tables_for(method), None, 1.0))
    # 2) Other traffic levels on the same demand, so the baselines exist at the levels the
    #    PPO models were evaluated on (x0.8 = 20% fewer cars, x1.2 = 20% more).
    for scale in config.SCALES:
        for method in config.MAIN_METHODS:
            for seed in config.SCALE_SEEDS:
                jobs.append((method, seed, tables_for(method), config.MAIN_ROUTE, scale))
    # 3) Other demand patterns, which the agent never trained on.
    for route in config.GEN_ROUTES:
        for method in config.GEN_METHODS:
            for seed in config.GEN_SEEDS:
                jobs.append((method, seed, tables_for(method), route, 1.0))

    # Runs are independent, so they can use several CPU cores at once.
    if config.WORKERS > 1:
        with ProcessPoolExecutor(max_workers=config.WORKERS) as pool:
            results = list(pool.map(run_job, jobs))
    else:
        results = [run_job(job) for job in jobs]

    summary_rows, timeseries_rows, all_decisions, scenario_rows = [], [], [], []
    fallback_count = 0
    decision_count = 0
    for method, seed, route, scale, summary, series, decisions, fallbacks, count in results:
        if route is None and scale == 1.0:
            fallback_count += fallbacks
            decision_count += count
            all_decisions.extend(decisions)
            summary_rows.append({"method": method, "seed": seed, **summary})
            for row in series:
                timeseries_rows.append({
                    "method": method, "seed": seed, "sim_time": row["sim_time"],
                    "system_total_stopped": row["system_total_stopped"],
                    "system_mean_waiting_time": row["system_mean_waiting_time"],
                })
        else:
            # Other demand patterns and other traffic levels go in one file: the route column
            # says which demand, the scale column which traffic level.
            scenario_rows.append({"route": route_name(route or config.MAIN_ROUTE), "method": method,
                                  "scale": scale, "seed": seed, **summary})

    metrics = ["mean_waiting", "mean_queue", "mean_total_waiting", "mean_speed", "throughput", "final_backlogged"]
    write_csv("eval_summary.csv", ["method", "seed"] + metrics, summary_rows)
    write_csv("eval_timeseries.csv", ["method", "seed", "sim_time", "system_total_stopped",
                                      "system_mean_waiting_time"], timeseries_rows)
    write_csv("generalization_summary.csv", ["route", "method", "scale", "seed"] + metrics, scenario_rows)
    if all_decisions:
        write_csv("decision_log.csv", list(all_decisions[0].keys()), all_decisions)

    import pandas as pd
    frame = pd.DataFrame(summary_rows)
    print("MAIN ROUTE (mean/std over %d eval seeds)" % len(config.EVAL_SEEDS))
    print(frame.groupby("method")[["mean_waiting", "mean_queue", "mean_total_waiting", "throughput", "final_backlogged"]]
      .agg(["mean", "std"]).to_string())
    learned = frame[frame.method == "q-learning"]
    for baseline in [m for m in config.MAIN_METHODS if m != "q-learning"]:
        base_frame = frame[frame.method == baseline]
        for column in ["mean_waiting", "mean_queue", "mean_total_waiting", "throughput"]:
            base = base_frame[column].mean()
            change = (learned[column].mean() - base) / base * 100.0 if base else 0.0
            print("q-learning vs", baseline, column, "percent change:", round(change, 2))
    share = fallback_count / decision_count if decision_count else 0.0
    print("share of decisions that used the unknown-state fallback:", round(share, 4))

    if scenario_rows:
        other = pd.DataFrame(scenario_rows)
        print()
        print("OTHER DEMAND PATTERNS AND TRAFFIC LEVELS")
        print(other.pivot_table(index=["route", "scale", "method"],
                      values=["mean_waiting", "mean_queue", "throughput", "final_backlogged"]).to_string())


if __name__ == "__main__":
    main()
