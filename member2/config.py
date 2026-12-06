import sys

# Constants only except quick-mode flags that control test duration.
NUM_EPISODES = 12
EPISODE_SECONDS = 3600
ALPHA = 0.1
GAMMA = 0.95
EPS_START = 1.0
EPS_MIN = 0.01
TRAIN_SEEDS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
EVAL_SEEDS = [100, 101, 102]
OUTPUT_DIR = "member2/outputs"
USE_LIBSUMO = False

QUICK = "--quick" in sys.argv
if QUICK:
    NUM_EPISODES = 2
    EPISODE_SECONDS = 300
    EVAL_SEEDS = [100]
