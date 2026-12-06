import csv
import os
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import member2.config as config
from member2.common import make_env, encode_state, greedy_action


def hold_steps_for(method, delta_time):
    # "cyclic-30s" -> switch to the next phase every 30 simulated seconds.
    seconds = int(method.split("-")[1].rstrip("s"))
    return max(1, seconds // delta_time)


def run_episode(method, seed, q_tables=None, route=None):
    # route=None means the main demand file. Return signature is unchanged (test_checks uses it).
    env = make_env(fixed_ts=(method == "fixed-time"), seed=seed,
                   num_seconds=config.EPISODE_SECONDS, system_info=True, route_file=route)
    obs = env.reset(seed=seed)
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
    # One (method, seed, route) run. Top-level function so worker processes can call it.
    method, seed, q_tables, route = job
    return (method, seed, route) + run_episode(method, seed, q_tables, route)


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

    jobs = []
    # Main demand pattern: every method, every evaluation seed.
    for method in config.MAIN_METHODS:
        for seed in config.EVAL_SEEDS:
            jobs.append((method, seed, q_tables if method == "q-learning" else None, None))
    # Generalization: other demand patterns the agent did not train on (one seed is enough, demand is fixed).
    for route in config.GEN_ROUTES:
        for method in config.GEN_METHODS:
            jobs.append((method, config.GEN_SEED, q_tables if method == "q-learning" else None, route))

    # Runs are independent, so they can use several CPU cores at once.
    if config.WORKERS > 1:
        with ProcessPoolExecutor(max_workers=config.WORKERS) as pool:
            results = list(pool.map(run_job, jobs))
    else:
        results = [run_job(job) for job in jobs]

    summary_rows, timeseries_rows, all_decisions, gen_rows = [], [], [], []
    fallback_count = 0
    decision_count = 0
    for method, seed, route, summary, series, decisions, fallbacks, count in results:
        if route is not None:
            gen_rows.append({"route": route_name(route), "method": method, "seed": seed, **summary})
            continue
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

    metrics = ["mean_waiting", "mean_queue", "mean_total_waiting", "mean_speed", "throughput", "final_backlogged"]
    write_csv("eval_summary.csv", ["method", "seed"] + metrics, summary_rows)
    write_csv("eval_timeseries.csv", ["method", "seed", "sim_time", "system_total_stopped",
                                      "system_mean_waiting_time"], timeseries_rows)
    write_csv("generalization_summary.csv", ["route", "method", "seed"] + metrics, gen_rows)
    if all_decisions:
        write_csv("decision_log.csv", list(all_decisions[0].keys()), all_decisions)

    import pandas as pd
    frame = pd.DataFrame(summary_rows)
    print("MAIN ROUTE (mean/std over eval seeds)")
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

    if gen_rows:
        gen = pd.DataFrame(gen_rows)
        print()
        print("GENERALIZATION (other demand patterns)")
        print(gen.pivot_table(index=["route", "method"],
                      values=["mean_waiting", "mean_queue", "mean_total_waiting", "throughput", "final_backlogged"]).to_string())


if __name__ == "__main__":
    main()