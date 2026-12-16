import os
import sys

# Always work from the repository root (traffic_env.py uses relative paths).
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO_ROOT)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import sumo_setup  # sets SUMO_HOME
import qlearning_agent.config as config


def enable_libsumo():
    # Ask traci to run as libsumo (no socket, about 6x faster).
    # The flag MUST be set before the first "import traci", and libsumo itself imports traci,
    # so we set the flag first and then check what we really got.
    os.environ["LIBSUMO_AS_TRACI"] = "1"
    try:
        import traci
        loaded = traci.start.__module__ != "traci.main"   # "traci.main" = normal socket traci
    except Exception:
        loaded = False
    if not loaded:
        # libsumo is blocked or missing: remove the flag so sumo_rl uses normal traci.
        os.environ.pop("LIBSUMO_AS_TRACI", None)
    return loaded


USING_LIBSUMO = config.USE_LIBSUMO and enable_libsumo()

import numpy as np

import traffic_env
from sumo_rl import SumoEnvironment


def make_env(fixed_ts=False, seed=42, num_seconds=3600, system_info=True, route_file=None, scale=1.0):
    # Same network and timing for every method, so the comparison is fair.
    # add_per_agent_info=False removes a big per-step cost that nobody uses.
    # system_info=False is used in training (metrics are sampled by hand instead).
    # route_file=None means the main demand file.
    # scale != 1.0 asks SUMO for a different traffic level (--scale 0.8 / 1.2), the same way
    # ppo_agent/eval_ppo.py does it, so both techniques are measured at the same levels.
    extra = "--no-step-log true" if scale == 1.0 else "--no-step-log true --scale %s" % scale
    return SumoEnvironment(
        net_file=traffic_env.NET_FILE,
        route_file=route_file or traffic_env.ROUTE_FILE,
        use_gui=False,
        num_seconds=num_seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=seed,
        fixed_ts=fixed_ts,
        add_system_info=system_info,
        add_per_agent_info=False,
        sumo_warnings=False,
        additional_sumo_cmd=extra,
    )


def coarse_bin(value):
    # 0 = empty lane, 1 = a few cars, 2 = medium queue, 3 = lane almost full.
    # Values are fractions of lane capacity (one car is about 0.05 on this map).
    if value < 0.04:
        return 0
    if value < 0.2:
        return 1
    if value < 0.5:
        return 2
    return 3


def encode_state(env, obs, ts):
    # Turn the observation into a hashable tuple: (phase, min_green, bins...).
    # Same layout as env.encode, so the logs and the XAI code work with both encodings.
    if config.ENCODING == "fine":
        return env.encode(obs, ts)
    phase_count = env.traffic_signals[ts].num_green_phases
    phase = int(np.argmax(obs[:phase_count]))
    min_green = float(obs[phase_count])
    bins = [coarse_bin(float(v)) for v in obs[phase_count + 1:]]
    return tuple([phase, min_green] + bins)


def greedy_action(q_table, state, action_space, current_phase):
    # Returns (action, used_fallback).
    # A state is "known" only if it was visited AND learned something (Q-values not all equal).
    # An all-zero row is a state that was created but never updated: argmax would always pick
    # action 0 and starve the other phases, so it is treated as unknown too.
    values = q_table.get(state)
    if values is not None and max(values) != min(values):
        return int(np.argmax(values)), False
    # Fallback for unknown states: round-robin (like a fixed cycle) once min_green allows
    # a switch (state[1] == 1), otherwise keep the current phase. Never freeze one phase.
    if state[1] == 1:
        return int((current_phase + 1) % action_space.n), True
    return int(current_phase), True