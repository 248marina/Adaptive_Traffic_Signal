from traffic_env import make_env

env = make_env()
obs = env.reset()
if isinstance(obs, tuple): 
    obs = obs[0]

ts = env.ts_ids[0]
ts_obj = env.traffic_signals[ts]

print("size of state:", len(obs[ts]))
print("number of green phases:", ts_obj.num_green_phases)
print("number of lanes:", len(ts_obj.lanes))
print("the state itself:", obs[ts])

env.close()