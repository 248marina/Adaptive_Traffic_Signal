import os
import pickle

import sumo_setup

import numpy as np

import qlearning_agent.config as config
from qlearning_agent.common import make_env
from sumo_rl.agents.ql_agent import QLAgent
from sumo_rl.exploration.epsilon_greedy import EpsilonGreedy


def coarse_encode(env, state, ts):
    # This improvement uses 3 bins low/medium/high instead of the 10 encoded bins.
    phase_count = env.traffic_signals[ts].num_green_phases
    phase = tuple(int(value) for value in state[:phase_count])
    min_green = int(state[phase_count])
    rest = []
    for value in state[phase_count + 1:]:
        rest.append(0 if value < 1.0 / 3.0 else 1 if value < 2.0 / 3.0 else 2)
    return tuple(list(phase) + [min_green] + rest)


def main():
    episode_count = max(config.NUM_EPISODES, 40)
    episode_seconds = config.EPISODE_SECONDS
    env = make_env(fixed_ts=False, seed=10, num_seconds=episode_seconds)
    reset = env.reset(seed=10)
    obs = reset[0] if isinstance(reset, tuple) else reset
    agents = {}
    for ts in env.ts_ids:
        state = coarse_encode(env, obs[ts], ts)
        exploration = EpsilonGreedy(initial_epsilon=1.0, min_epsilon=0.01, decay=0.999)
        agents[ts] = QLAgent(
            starting_state=state,
            state_space=env.observation_spaces(ts),
            action_space=env.action_spaces(ts),
            alpha=config.ALPHA,
            gamma=config.GAMMA,
            exploration_strategy=exploration,
        )
    for episode in range(episode_count):
        seed = config.TRAIN_SEEDS[episode % len(config.TRAIN_SEEDS)]
        reset = env.reset(seed=seed)
        obs = reset[0] if isinstance(reset, tuple) else reset
        for ts in env.ts_ids:
            state = coarse_encode(env, obs[ts], ts)
            if state not in agents[ts].q_table:
                agents[ts].q_table[state] = [0.0] * agents[ts].action_space.n
            agents[ts].state = state
            agents[ts].action = None
        while True:
            actions = {ts: agents[ts].act() for ts in env.ts_ids}
            next_obs, rewards, dones, info = env.step(actions)
            for ts in env.ts_ids:
                if ts in next_obs:
                    state = coarse_encode(env, next_obs[ts], ts)
                    if state not in agents[ts].q_table:
                        agents[ts].q_table[state] = [0.0] * agents[ts].action_space.n
                    agents[ts].learn(state, float(rewards[ts]))
            if dones["__all__"]:
                break
    path = os.path.join(config.OUTPUT_DIR, "coarse_q_tables.pkl")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    with open(path, "wb") as handle:
        pickle.dump({ts: agents[ts].q_table for ts in env.ts_ids}, handle)
    env.close()
    print("coarse encoding training complete")


if __name__ == "__main__":
    main()
