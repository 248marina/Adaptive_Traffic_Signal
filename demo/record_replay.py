"""Record a real SUMO episode into a small data file the web GUI can replay.

The GUI must never invent vehicle positions. This script drives the actual
simulator with one controller (fixed-time, Q-learning or PPO), samples the
state every few simulated seconds, and writes demo/data/replay_<method>.js.

Run from the repository root (needs SUMO, see requirements.txt):

    python demo/record_replay.py --method ppo --seconds 1200 --every 2
    python demo/record_replay.py --method fixed-time --seconds 1200 --every 2
    python demo/record_replay.py --method q-learning --seconds 1200 --every 2

Each frame stores: simulation time, every vehicle (a stable integer id, x, y,
heading, speed) and the active green phase of every traffic light, plus the
running metrics. Vehicles carry an id so the viewer can follow one car from
frame to frame and interpolate its motion instead of teleporting it.
"""
import argparse
import json
import os
import pickle
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO_ROOT)
sys.path.insert(0, REPO_ROOT)

parser = argparse.ArgumentParser()
parser.add_argument("--method", default="ppo", choices=["fixed-time", "cyclic-10s", "q-learning", "ppo"])
parser.add_argument("--seconds", type=int, default=1200)
parser.add_argument("--every", type=int, default=2, help="sample one frame every N simulated seconds")
parser.add_argument("--seed", type=int, default=100)
parser.add_argument("--route", default=None)
parser.add_argument("--model", default="ppo_agent/models/ppo_4x4_300000_s1.zip")
parser.add_argument("--q-table", default="qlearning_agent/outputs/q_tables.pkl")
parser.add_argument("--out", default="demo/data")
args = parser.parse_args()

os.environ["LIBSUMO_AS_TRACI"] = "1"  # fastest: SUMO inside the process, no GUI, no socket

import numpy as np  # noqa: E402

import sumo_setup  # noqa: E402,F401  (sets SUMO_HOME)
import traffic_env  # noqa: E402
from sumo_rl import SumoEnvironment  # noqa: E402

route = args.route or traffic_env.ROUTE_FILE

env = SumoEnvironment(
    net_file=traffic_env.NET_FILE,
    route_file=route,
    use_gui=False,
    num_seconds=args.seconds,
    min_green=5,
    delta_time=5,
    sumo_seed=args.seed,
    fixed_ts=(args.method == "fixed-time"),
    add_system_info=True,
    add_per_agent_info=False,
    sumo_warnings=False,
    additional_sumo_cmd="--no-step-log true",
)

# --- load the controller -------------------------------------------------
q_tables = None
model = None
if args.method == "q-learning":
    with open(args.q_table, "rb") as handle:
        q_tables = pickle.load(handle)
    from qlearning_agent.common import encode_state, greedy_action
elif args.method == "ppo":
    from stable_baselines3 import PPO
    model = PPO.load(args.model, device="cpu")

hold = 2  # cyclic-10s at delta_time 5 -> switch every 2 steps


def choose_actions(obs, counters):
    if args.method == "fixed-time":
        return None
    if args.method == "random":
        return {ts: env.action_spaces(ts).sample() for ts in env.ts_ids}
    actions = {}
    for ts in env.ts_ids:
        if ts not in obs:
            continue
        phases = env.traffic_signals[ts].num_green_phases
        current = int(np.argmax(obs[ts][:phases]))
        if args.method == "cyclic-10s":
            counters[ts] += 1
            if counters[ts] >= hold:
                actions[ts] = (current + 1) % phases
                counters[ts] = 0
            else:
                actions[ts] = current
        elif args.method == "q-learning":
            state = encode_state(env, obs[ts], ts)
            action, _fallback = greedy_action(q_tables[ts], state, env.action_spaces(ts), current)
            actions[ts] = action
        else:
            value = model.predict(np.asarray(obs[ts], dtype=np.float32), deterministic=True)[0]
            actions[ts] = int(np.asarray(value).reshape(-1)[0])
    return actions


# Vehicles are identified across frames by a small integer, assigned the first
# time a vehicle appears. The viewer uses it to interpolate one car's motion.
veh_ids = {}
last_metrics = {"waiting": 0.0, "queue": 0, "arrived": 0, "speed": 0.0, "t": 0}


def snapshot(sim_time):
    # Vehicles: quantised to 0.5 m, 5 degrees and 0.1 m/s so the file stays small.
    vehicles = []
    for vid in env.sumo.vehicle.getIDList():
        index = veh_ids.setdefault(vid, len(veh_ids))
        x, y = env.sumo.vehicle.getPosition(vid)
        angle = env.sumo.vehicle.getAngle(vid) % 360.0
        speed = env.sumo.vehicle.getSpeed(vid)
        vehicles.append([
            index,
            int(round(x * 2)),
            int(round(y * 2)),
            int(round(angle / 5.0)) % 72,
            int(round(speed * 10)),
        ])
    # Signals: the live red/yellow/green state string of each junction. The
    # learning controllers set the state directly instead of switching to a
    # programmed phase, so the phase index would stay at 0 all episode; the
    # state string is what actually drives the lights.
    signals = {}
    for ts in env.ts_ids:
        signals[str(ts)] = env.sumo.trafficlight.getRedYellowGreenState(ts)
    return {
        "t": int(round(sim_time)),
        "v": vehicles,
        "s": signals,
        "m": dict(last_metrics),
    }


obs = env.reset(seed=args.seed)
if isinstance(obs, tuple):
    obs = obs[0]
counters = {ts: 0 for ts in env.ts_ids}
frames = []

# The controller decides every delta_time seconds, but SUMO itself advances one
# second at a time. Hooking the one-second step lets us sample the true vehicle
# positions in between decisions without touching what the controller does.
original_sumo_step = env._sumo_step
original_compute_info = env._compute_info


def hooked_compute_info():
    info = original_compute_info()
    last_metrics.update({
        "waiting": round(float(info.get("system_mean_waiting_time", 0.0)), 3),
        "queue": int(info.get("system_total_stopped", 0)),
        "arrived": int(info.get("system_total_arrived", 0)),
        "speed": round(float(info.get("system_mean_speed", 0.0)), 2),
        "t": int(round(env.sim_step)),
    })
    return info


def hooked_sumo_step():
    original_sumo_step()
    now = env.sumo.simulation.getTime()
    if int(round(now)) % args.every == 0:
        frames.append(snapshot(now))


env._compute_info = hooked_compute_info
env._sumo_step = hooked_sumo_step

while True:
    actions = choose_actions(obs, counters)
    obs, _rewards, dones, info = env.step(actions)
    if dones["__all__"]:
        break

env.close()

payload = {
    "method": args.method,
    "seed": args.seed,
    "route": os.path.basename(route),
    "seconds": args.seconds,
    "every": args.every,
    "network": "4x4-Lucas",
    "vehicles": len(veh_ids),
    "source": "recorded from a real SUMO run by demo/record_replay.py",
    "frames": frames,
}
os.makedirs(args.out, exist_ok=True)
name = args.method.replace("-", "_")
path = os.path.join(args.out, "replay_" + name + ".js")
with open(path, "w") as handle:
    handle.write("// Generated by demo/record_replay.py - real SUMO replay, do not edit by hand.\n")
    handle.write("window.REPLAYS = window.REPLAYS || {};\n")
    handle.write("window.REPLAYS[%s] = " % json.dumps(args.method))
    json.dump(payload, handle, separators=(",", ":"))
    handle.write(";\n")

print("method", args.method, "frames", len(frames), "file", path,
      "size_MB", round(os.path.getsize(path) / 1e6, 2))
print("last metrics", frames[-1]["m"])
