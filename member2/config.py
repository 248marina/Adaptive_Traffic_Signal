import os
import sys

# Constants only. Change numbers here, nowhere else.

# ---- Training ----
NUM_EPISODES = 40          # more episodes = better policy, longer run
EPISODE_SECONDS = 3600     # simulated seconds per episode
ALPHA = 0.1                # learning rate
GAMMA = 0.95               # discount factor
EPS_START = 1.0            # start fully random
EPS_MIN = 0.01             # never go below this
# Training seeds must NOT overlap with evaluation seeds (no peeking at test traffic).
TRAIN_SEEDS = [10, 20, 30, 40, 50, 60, 70, 80, 90]
EVAL_SEEDS = [100, 101, 102]
OUTPUT_DIR = "member2/outputs"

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