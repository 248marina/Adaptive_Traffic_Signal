from traffic_env import make_env

env = make_env(use_gui=True)
print(len(env.ts_ids), "agents")
env.reset()
for _ in range(500):
    actions = {ts: env.action_spaces(ts).sample() for ts in env.ts_ids}
    env.step(actions)

for ts in env.ts_ids:
    print(ts, "| state:", env.observation_spaces(ts).shape,
          "| actions:", env.action_spaces(ts).n)
    
env.close()