import sumo_setup
import os

import member2.config as config

# This flag must be set before sumo_rl imports because env.py reads it once.
if config.USE_LIBSUMO:
    os.environ["LIBSUMO_AS_TRACI"] = "1"

import numpy as np

import traffic_env
from sumo_rl import SumoEnvironment


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO_ROOT)


def make_env(fixed_ts=False, seed=42, num_seconds=3600):
    # The same network and timing settings keep all policy comparisons fair.
    return SumoEnvironment(
        net_file=traffic_env.NET_FILE,
        route_file=traffic_env.ROUTE_FILE,
        use_gui=False,
        num_seconds=num_seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=seed,
        fixed_ts=fixed_ts,
    )


def greedy_action(q_table, state, action_space, current_phase):
    # Greedy fallback keeps the current phase when a tabular state is unseen.
    if state in q_table:
        return int(np.argmax(q_table[state])), False
    return int(current_phase), True


def collect_info(info, store):
    # Store only the scalar values needed for later CSV and plot analysis.
    store.append(info)
