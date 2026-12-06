import os
import sys

# Constants only. Change numbers here, nowhere else.

# ---- Training ----
NUM_EPISODES = 40          # more episodes = better policy, longer run (60-80 if MULTI_ROUTE_TRAINING)
EPISODE_SECONDS = 3600     # simulated seconds per episode
ALPHA = 0.1                # learning rate
GAMMA = 0.95               # discount factor
EPS_START = 1.0            # start fully random
EPS_MIN = 0.01             # never go below this
# Training seeds must NOT overlap with evaluation seeds (no peeking at test traffic).
TRAIN_SEEDS = [10, 20, 30, 40, 50, 60, 70, 80, 90]
EVAL_SEEDS = [100, 101, 102]
OUTPUT_DIR = "member2/outputs"

# ---- Routes (traffic demand files) ----
ROUTE_DIR = "sumo_rl/nets/4x4-Lucas"
MAIN_ROUTE = ROUTE_DIR + "/4x4c1c2c1c2.rou.xml"
# Extra demand patterns used ONLY for the generalization test (never trained on by default).
ALL_GEN_ROUTES = [ROUTE_DIR + "/4x4c1.rou.xml",
                   ROUTE_DIR + "/4x4c2.rou.xml",
                   ROUTE_DIR + "/4x4c2c1.rou.xml"]
# Optional: train on several demand patterns so the policy generalizes better.
# If True, routes listed in TRAIN_ROUTE_FILES are used in turn and are removed from the generalization test.
MULTI_ROUTE_TRAINING = False
TRAIN_ROUTE_FILES = [MAIN_ROUTE, ROUTE_DIR + "/4x4c2.rou.xml"]

# ---- Evaluation ----
MAIN_METHODS = ["fixed-time", "cyclic-5s", "cyclic-10s", "cyclic-15s", "cyclic-30s", "random", "q-learning"]
GEN_METHODS = ["fixed-time", "cyclic-10s", "cyclic-30s", "q-learning"]
GEN_SEED = 100

# ---- Speed settings ----
USE_LIBSUMO = True         # about 6x faster than traci; common.py falls back to traci if it fails
ENCODING = "fine"          # "fine" = library 10 bins (best measured); "coarse" = 4 bins, smaller table
SAMPLE_EVERY = 6           # during training read system metrics every 6 steps (30 sim seconds)
WORKERS = max(1, min(4, (os.cpu_count() or 2) - 1))   # parallel evaluation processes

# ---- Quick mode: only for testing that the code runs ----
QUICK = "--quick" in sys.argv
if QUICK:
    NUM_EPISODES = 2
    EPISODE_SECONDS = 300
    EVAL_SEEDS = [100]
    WORKERS = 1
    ALL_GEN_ROUTES = ALL_GEN_ROUTES[:1]

if MULTI_ROUTE_TRAINING:
    GEN_ROUTES = [r for r in ALL_GEN_ROUTES if r not in TRAIN_ROUTE_FILES]
else:
    GEN_ROUTES = list(ALL_GEN_ROUTES)