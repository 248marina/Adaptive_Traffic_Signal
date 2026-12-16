# Member 2: Q-learning and Explainable AI

Run all commands from the repository root in the project virtual environment.

```powershell
.\.venv\Scripts\python.exe -m qlearning_agent.verify_setup
.\.venv\Scripts\python.exe -m qlearning_agent.run_all --quick
.\.venv\Scripts\python.exe -m qlearning_agent.test_checks
.\.venv\Scripts\python.exe -m qlearning_agent.run_all
```

Files:

- `config.py`: episode, epsilon, seed, and output constants.
- `common.py`: shared environment construction and greedy fallback.
- `verify_setup.py`: headless setup verification.
- `train_qlearning.py`: tabular Q-learning training.
- `evaluate.py`: fixed-time, random, and trained-policy evaluation.
- `explain_xai.py`: surrogate models and permutation explanations.
- `plot_results.py`: training and evaluation plots.
- `run_all.py`: ordered full pipeline runner.
- `coarse_encode.py`: documented coarse-state improvement attempt.
- `test_checks.py`: plain-assert test gates.
- `outputs/`: generated CSV, PKL, text, and PNG files.

## Results

The files in `outputs/` are real SUMO episodes, not placeholders:

- `eval_summary.csv` recomputes from `eval_timeseries.csv` (720 steps per run, 70 runs) to 1e-15 s
  on waiting time and 0 on queue length.
- `decision_log.csv` holds all 115,200 per-agent decisions of the ten evaluation seeds
  (720 steps x 16 signals x 10 seeds).
- `training_log.csv` holds the 40 training episodes behind `q_tables.pkl`, with epsilon falling
  from 0.899 to 0.014.
- 1.1% of the evaluated decisions fell back to the round-robin rule, so the policy that was
  measured is the learned one.

Every row of `eval_summary.csv` reproduces, including `random`: `evaluate.py` now seeds the
gymnasium action spaces from the evaluation seed (`env.action_spaces(ts).seed(seed * 100 + i)`),
because `reset(seed=...)` seeds the environment and not the action-space samplers. Before that
change the `random` rows were the only ones that drifted on a rerun. We re-ran the whole table on
a Linux machine with libsumo 1.29 and got the same numbers to the last digit.

`comparison_analysis/build_comparison.py` re-runs those checks and `comparison_analysis/REPORT_comparison_analysis.md` section 4.2
records what they do and do not prove. Headline numbers on the training demand (ten evaluation
seeds, 100-109): Q-learning 0.518 s mean waiting and 32.6 halting vehicles, against 6.895 s and
124.3 for the network's default fixed-time program and 0.429 s / 34.9 for a hand-written 5 s
cyclic plan.
Q-learning does not beat that cyclic plan on waiting time; section 4.5 of the report has the paired
tests.

## Running it here

`common.py` sets `LIBSUMO_AS_TRACI` and falls back to plain traci when libsumo cannot load, so the
same code runs with or without libsumo (about 6x slower without). If SUMO itself is blocked by an
application-control policy, `verify_setup` fails and no episode can run at all; the committed
results above are the record of the runs that were made, and `verify_setup` is the first command
to run on a new machine.
