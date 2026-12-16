"""Member 3: PPO training on the 4x4-Lucas grid (16 traffic lights, one shared policy).

Run from the repository root, inside the project venv:
    python -m ppo_agent.train_ppo --timesteps 5000 --seconds 1000 --libsumo      # smoke test
    python -m ppo_agent.train_ppo --timesteps 300000 --seconds 3600 --libsumo    # standard run

Multi-demand training (to improve generalization): the policy trains on several demand
files in turn, e.g.
    python -m ppo_agent.train_ppo --timesteps 600000 --seconds 3600 --seed 1 --libsumo \
        --train-routes sumo_rl/nets/4x4-Lucas/4x4c1c2c1c2.rou.xml sumo_rl/nets/4x4-Lucas/4x4c1.rou.xml sumo_rl/nets/4x4-Lucas/4x4c2.rou.xml \
        --cycles 4
-> 3 routes x 4 cycles = 12 chunks of 50,000 timesteps, alternating routes. Same policy all along.

Note: 1 environment step = 16 timesteps (one per traffic light, shared policy).
One full 3600 s episode = 720 env steps = 11520 timesteps.

Outputs:
    ppo_agent/models/ppo_4x4_<tag>.zip          the trained model
    ppo_agent/outputs/progress_<tag>.csv        learning curve (for convergence analysis)
    ppo_agent/outputs/training_time.txt         one line per run (execution time)
"""
import argparse
import csv
import math
import os
import sys
import time

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO_ROOT)
os.chdir(REPO_ROOT)  # traffic_env uses relative paths to sumo_rl/nets/...

parser = argparse.ArgumentParser()
parser.add_argument("--timesteps", type=int, default=5000)
parser.add_argument("--seconds", type=int, default=1000, help="simulated seconds per episode")
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--lr", type=float, default=3e-4)
parser.add_argument("--gamma", type=float, default=0.99)
parser.add_argument("--n-steps", type=int, default=128)
parser.add_argument("--batch-size", type=int, default=256)
parser.add_argument("--train-routes", nargs="+", default=None,
                    help="demand files to alternate between (default: only the standard 4x4c1c2c1c2)")
parser.add_argument("--cycles", type=int, default=1, help="how many times to loop over --train-routes")
parser.add_argument("--tag", default=None, help="name for this run (default: <timesteps>_s<seed>[_multi])")
parser.add_argument("--out", default="ppo_agent/outputs")
parser.add_argument("--libsumo", action="store_true", help="much faster; needs: pip install libsumo==1.29.0")
args = parser.parse_args()

if args.libsumo:
    os.environ["LIBSUMO_AS_TRACI"] = "1"  # must be set before importing sumo_rl

import numpy as np  # noqa: E402
import sumo_setup  # noqa: E402,F401  (sets SUMO_HOME for the pip-installed SUMO)
try:  # noqa: E402
    import supersuit as ss
except ImportError:  # pragma: no cover - only reached when the optional extra is missing
    raise SystemExit(
        "PPO training needs supersuit, which is not in the core requirements because it pulls in\n"
        "tinyscaler, a C extension with no Windows wheel for Python 3.13.\n\n"
        "  python -m pip install -r requirements-ppo.txt\n\n"
        "On Windows use Python 3.11 or 3.12 for this: tinyscaler ships wheels for 3.8 to 3.12 only.\n"
        "Everything else in the repository (checks, evaluation, comparison, SHAP, dashboard, demo)\n"
        "runs without it."
    )
import traffic_env  # noqa: E402
from stable_baselines3 import PPO  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback  # noqa: E402
from stable_baselines3.common.utils import set_random_seed  # noqa: E402
from stable_baselines3.common.vec_env import VecMonitor  # noqa: E402
from sumo_rl import parallel_env  # noqa: E402

routes = args.train_routes or [traffic_env.ROUTE_FILE]
multi = args.train_routes is not None
tag = args.tag or f"{args.timesteps}_s{args.seed}" + ("_multi" if multi else "")
os.makedirs(args.out, exist_ok=True)
os.makedirs("ppo_agent/models", exist_ok=True)
progress_path = os.path.join(args.out, f"progress_{tag}.csv")


class ProgressCallback(BaseCallback):
    """Appends one CSV row after every rollout: timesteps, route, mean episode reward/length, elapsed time."""

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.t0 = time.time()
        self.route = ""
        with open(self.path, "w", newline="") as f:
            csv.writer(f).writerow(["timesteps", "route", "ep_rew_mean", "ep_len_mean", "elapsed_s"])

    def _on_step(self):
        return True

    def _on_rollout_end(self):
        buf = self.model.ep_info_buffer
        rew = float(np.mean([e["r"] for e in buf])) if len(buf) else float("nan")
        length = float(np.mean([e["l"] for e in buf])) if len(buf) else float("nan")
        with open(self.path, "a", newline="") as f:
            csv.writer(f).writerow([self.num_timesteps, self.route, rew, length, round(time.time() - self.t0, 1)])


def build_env(route, sumo_seed):
    # Same network / timing as every other member (see traffic_env.py); only the demand file can change.
    env = parallel_env(
        net_file=traffic_env.NET_FILE,
        route_file=route,
        use_gui=False,
        num_seconds=args.seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=sumo_seed,
    )
    # 16 agents -> 16 parallel "copies" that all feed ONE shared policy (parameter sharing).
    env = ss.pad_observations_v0(env)
    env = ss.pad_action_space_v0(env)
    env = ss.pettingzoo_env_to_vec_env_v1(env)
    env = ss.concat_vec_envs_v1(env, 1, num_cpus=0, base_class="stable_baselines3")
    return VecMonitor(env)


n_chunks = len(routes) * args.cycles
chunk_steps = math.ceil(args.timesteps / n_chunks)
callback = ProgressCallback(progress_path)
set_random_seed(args.seed)  # PPO(seed=...) calls env.seed(), which SuperSuit's wrapper does not have

model = None
env = None
start = time.time()
for i in range(n_chunks):
    route = routes[i % len(routes)]
    if env is not None:
        env.close()  # libsumo can only run one simulation at a time
    env = build_env(route, args.seed + i)
    callback.route = os.path.basename(route).replace(".rou.xml", "")
    if model is None:
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=args.lr,
            gamma=args.gamma,
            n_steps=args.n_steps,
            batch_size=args.batch_size,
            verbose=1,
            device="cpu",
        )
    else:
        model.set_env(env)
    print(f"--- chunk {i + 1}/{n_chunks} on {callback.route} ---")
    model.learn(total_timesteps=chunk_steps, callback=callback, reset_num_timesteps=False)
elapsed = time.time() - start

model_path = f"ppo_agent/models/ppo_4x4_{tag}"
model.save(model_path)
print(f"Saved model to {model_path}.zip")
print(f"Training time: {elapsed:.1f} s")
with open(os.path.join(args.out, "training_time.txt"), "a") as f:
    f.write(f"tag={tag},timesteps={model.num_timesteps},seconds={args.seconds},seed={args.seed},"
            f"lr={args.lr},n_steps={args.n_steps},routes={len(routes)}x{args.cycles},train_time_s={elapsed:.1f}\n")
env.close()