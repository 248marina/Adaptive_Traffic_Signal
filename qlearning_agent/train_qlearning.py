import csv
import os
import pickle
import time

import qlearning_agent.config as config
from qlearning_agent.common import make_env, encode_state  # import common BEFORE sumo_rl (libsumo flag)
from sumo_rl.agents.ql_agent import QLAgent
from sumo_rl.exploration.epsilon_greedy import EpsilonGreedy


def make_decay(delta_time=5):
    # Epsilon shrinks once per act() call. This decay makes it reach about 0.05
    # after 70 percent of all decisions one agent will make in the whole training.
    steps = 0.7 * config.NUM_EPISODES * config.EPISODE_SECONDS / delta_time
    return (0.05 / config.EPS_START) ** (1.0 / steps)


def start_episode(agent, state):
    # New episode: keep the learned Q-table, only reset the agent's current state.
    if state not in agent.q_table:
        agent.q_table[state] = [0.0] * agent.action_space.n
    agent.state = state
    agent.action = None
    agent.acc_reward = 0.0


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    # system_info=False: the env would read every vehicle at every step. We sample instead.
    env = make_env(fixed_ts=False, seed=config.TRAIN_SEEDS[0],
                   num_seconds=config.EPISODE_SECONDS, system_info=False)
    decay = make_decay(env.delta_time)
    obs = env.reset(seed=config.TRAIN_SEEDS[0])

    agents = {}
    for ts in env.ts_ids:
        # Each agent gets its OWN exploration object (a shared one would decay 16x too fast).
        exploration = EpsilonGreedy(
            initial_epsilon=config.EPS_START,
            min_epsilon=config.EPS_MIN,
            decay=decay,
        )
        agents[ts] = QLAgent(
            starting_state=encode_state(env, obs[ts], ts),
            state_space=env.observation_spaces(ts),
            action_space=env.action_spaces(ts),
            alpha=config.ALPHA,
            gamma=config.GAMMA,
            exploration_strategy=exploration,
        )

    log_file = open(os.path.join(config.OUTPUT_DIR, "training_log.csv"), "w", newline="")
    writer = csv.writer(log_file)
    writer.writerow([
        "episode", "seed", "total_reward", "mean_waiting_time",
        "mean_total_stopped", "final_arrived", "epsilon", "average_qtable_size",
    ])
    started = time.time()

    for episode in range(config.NUM_EPISODES):
        seed = config.TRAIN_SEEDS[episode % len(config.TRAIN_SEEDS)]
        if config.MULTI_ROUTE_TRAINING:
            # Use a different demand pattern each episode (env.reset restarts SUMO with env._route).
            env._route = config.TRAIN_ROUTE_FILES[episode % len(config.TRAIN_ROUTE_FILES)]
        obs = env.reset(seed=seed)
        for ts in env.ts_ids:
            start_episode(agents[ts], encode_state(env, obs[ts], ts))

        total_reward = 0.0
        waiting_values = []
        stopped_values = []
        step_count = 0
        while True:
            actions = {ts: agents[ts].act() for ts in env.ts_ids}
            next_obs, rewards, dones, info = env.step(actions)
            step_count += 1
            total_reward += sum(float(rewards[ts]) for ts in rewards)
            # Read system metrics only every few steps (big time saver, same averages).
            if step_count % config.SAMPLE_EVERY == 0:
                system = env._get_system_info()
                waiting_values.append(float(system["system_mean_waiting_time"]))
                stopped_values.append(float(system["system_total_stopped"]))
            for ts in env.ts_ids:
                if ts in next_obs:
                    agents[ts].learn(encode_state(env, next_obs[ts], ts), float(rewards[ts]))
            if dones["__all__"]:
                break

        epsilon = sum(agents[ts].exploration.epsilon for ts in env.ts_ids) / len(env.ts_ids)
        mean_wait = sum(waiting_values) / len(waiting_values) if waiting_values else 0.0
        mean_stopped = sum(stopped_values) / len(stopped_values) if stopped_values else 0.0
        mean_qsize = sum(len(agents[ts].q_table) for ts in env.ts_ids) / len(env.ts_ids)
        writer.writerow([episode + 1, seed, total_reward, mean_wait, mean_stopped,
                         env.num_arrived_vehicles, epsilon, mean_qsize])
        log_file.flush()
        print("episode", episode + 1, "reward", round(total_reward, 1),
              "wait", round(mean_wait, 2), "epsilon", round(epsilon, 4),
              "elapsed_seconds", round(time.time() - started, 1), flush=True)

    log_file.close()
    with open(os.path.join(config.OUTPUT_DIR, "q_tables.pkl"), "wb") as handle:
        pickle.dump({ts: agents[ts].q_table for ts in env.ts_ids}, handle)
    env.close()
    print("training complete")


if __name__ == "__main__":
    main()