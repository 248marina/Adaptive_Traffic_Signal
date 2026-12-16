import os
import sys

import sumo_setup


os.chdir(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from qlearning_agent.common import make_env
from traffic_env import make_env as base_make_env


def main():
    # A headless environment verifies SUMO and TraCI integration in this repository.
    env = make_env(fixed_ts=False, seed=42, num_seconds=100)
    reset = env.reset(seed=42)
    obs = reset[0] if isinstance(reset, tuple) else reset
    print("number of agents:", len(env.ts_ids))
    for ts in env.ts_ids:
        print(ts, "state_shape:", env.observation_spaces(ts).shape,
              "action_count:", env.action_spaces(ts).n)
    for _ in range(20):
        actions = {ts: env.action_spaces(ts).sample() for ts in env.ts_ids}
        env.step(actions)
    env.close()
    print("verify_setup.py: PASS")


if __name__ == "__main__":
    main()
