"""Test 1: does my numpy copy of the PPO policy reproduce ppo_agent's published evaluation?"""
import os, sys, argparse
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO); os.chdir(REPO)
os.environ["LIBSUMO_AS_TRACI"] = "1"
import numpy as np, pandas as pd
import sumo_setup  # noqa
import traffic_env
from sumo_rl import SumoEnvironment
from explainability.np_policy import NumpyPolicy

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True); ap.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102])
ap.add_argument("--expected", required=True); ap.add_argument("--seconds", type=int, default=3600)
a = ap.parse_args()
pol = NumpyPolicy(a.model)
rows = []
for seed in a.seeds:
    env = SumoEnvironment(net_file=traffic_env.NET_FILE, route_file=traffic_env.ROUTE_FILE, use_gui=False,
                          num_seconds=a.seconds, min_green=5, delta_time=5, sumo_seed=seed)
    obs = env.reset(seed=seed); obs = obs[0] if isinstance(obs, tuple) else obs
    s = []
    while True:
        ids = [t for t in env.ts_ids if t in obs]
        acts = pol.predict(np.array([obs[t] for t in ids], dtype=np.float32))
        obs, _, d, info = env.step({t: int(x) for t, x in zip(ids, acts)})
        s.append(info)
        if d["__all__"]: break
    rows.append(dict(seed=seed, mean_waiting=np.mean([i["system_mean_waiting_time"] for i in s]),
                     mean_queue=np.mean([i["system_total_stopped"] for i in s]),
                     throughput=int(s[-1].get("system_total_arrived", 0))))
    env.close(); print(rows[-1], flush=True)
mine = pd.DataFrame(rows).set_index("seed")
exp = pd.read_csv(a.expected).set_index("seed")[["mean_waiting", "mean_queue", "throughput"]]
print("\nMINE\n", mine.round(3), "\nMEMBER3 (published)\n", exp.round(3))
print("\nmax relative diff:", float(((mine - exp.loc[mine.index]).abs() / exp.loc[mine.index].abs()).max().max()))
