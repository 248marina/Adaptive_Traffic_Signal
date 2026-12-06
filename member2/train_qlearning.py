import csv
import os
import pickle
import time

import sumo_setup

import member2.config as config
from member2.common import make_env
from sumo_rl.agents.ql_agent import QLAgent
from sumo_rl.exploration.epsilon_greedy import EpsilonGreedy


def get_episode_seconds():
    # One episode advances by delta_time for each environment step.
    return config.EPISODE_SECONDS


def make_decay(delta_time=5):
    # Epsilon reaches about 0.05 at 70 percent of the planned training experience.
    steps = 0.7 * config.NUM_EPISODES * config.EPISODE_SECONDS / delta_time
    return (0.05 / config.EPS_START) ** (1.0 / steps)


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    env = make_env(fixed_ts=False, seed=config.TRAIN_SEEDS[0],
                   num_seconds=get_episode_seconds())
    delta_time = env.delta_time
    decay = make_decay(delta_time)
    reset = env.reset(seed=config.TRAIN_SEEDS[0])
    obs = reset[0] if isinstance(reset, tuple) else reset
    agents = {}
    for ts in env.ts_ids:
        state = env.encode(obs[ts], ts)
        exploration = EpsilonGreedy(
            initial_epsilon=config.EPS_START,
            min_epsilon=config.EPS_MIN,
            decay=decay,
        )
        agent = QLAgent(
            starting_state=state,
            state_space=env.observation_spaces(ts),
            action_space=env.action_spaces(ts),
            alpha=config.ALPHA,
            gamma=config.GAMMA,
            exploration_strategy=exploration,
        )
        agents[ts] = agent

    log_path = os.path.join(config.OUTPUT_DIR, "training_log.csv")
    log_file = open(log_path, "w", newline="")
    writer = csv.writer(log_file)
    writer.writerow([
        "episode", "seed", "total_reward", "mean_waiting_time",
        "mean_total_stopped", "final_arrived", "epsilon", "average_qtable_size",
    ])
    started = time.time()
    for episode in range(config.NUM_EPISODES):
        seed = config.TRAIN_SEEDS[episode % len(config.TRAIN_SEEDS)]
        reset = env.reset(seed=seed)
        obs = reset[0] if isinstance(reset, tuple) else reset
        total_reward = 0.0
        waiting_values = []
        stopped_values = []
        final_arrived = 0
        for ts in env.ts_ids:
            state = env.encode(obs[ts], ts)
            agent = agents[ts]
            if state not in agent.q_table:
                agent.q_table[state] = [0.0] * agent.action_space.n
            agent.state = state
            agent.action = None
            agent.acc_reward = 0.0

        while True:
            actions = {ts: agents[ts].act() for ts in env.ts_ids}
            next_obs, rewards, dones, info = env.step(actions)
            total_reward += sum(float(rewards[ts]) for ts in env.ts_ids if ts in rewards)
            waiting_values.append(float(info.get("system_mean_waiting_time", 0.0)))
            stopped_values.append(float(info.get("system_total_stopped", 0.0)))
            final_arrived = int(info.get("system_total_arrived", 0))
            for ts in env.ts_ids:
                if ts in next_obs:
                    next_state = env.encode(next_obs[ts], ts)
                    agents[ts].learn(next_state, float(rewards[ts]))
            if dones["__all__"]:
                break

        epsilons = [agents[ts].exploration.epsilon for ts in env.ts_ids]
        mean_wait = sum(waiting_values) / len(waiting_values) if waiting_values else 0.0
        mean_stopped = sum(stopped_values) / len(stopped_values) if stopped_values else 0.0
        mean_qsize = sum(len(agents[ts].q_table) for ts in env.ts_ids) / len(env.ts_ids)
        epsilon = sum(epsilons) / len(epsilons)
        writer.writerow([
            episode + 1, seed, total_reward, mean_wait, mean_stopped,
            final_arrived, epsilon, mean_qsize,
        ])
        log_file.flush()
        elapsed = time.time() - started
        print("episode", episode + 1, "elapsed_seconds", round(elapsed, 2),
              "epsilon", round(epsilon, 4))

    log_file.close()
    q_tables = {ts: agents[ts].q_table for ts in env.ts_ids}
    with open(os.path.join(config.OUTPUT_DIR, "q_tables.pkl"), "wb") as handle:
        pickle.dump(q_tables, handle)
    env.close()
    print("training complete")


if __name__ == "__main__":
    main()
