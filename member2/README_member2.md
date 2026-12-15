# Member 2: Q-learning and Explainable AI

Run all commands from the repository root in the project virtual environment.

```powershell
.\.venv\Scripts\python.exe -m member2.verify_setup
.\.venv\Scripts\python.exe -m member2.run_all --quick
.\.venv\Scripts\python.exe -m member2.test_checks
.\.venv\Scripts\python.exe -m member2.run_all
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

- `eval_summary.csv` recomputes from `eval_timeseries.csv` (720 steps per run, 21 runs) to 1e-14 s
  on waiting time and 0 on queue length.
- `decision_log.csv` holds all 34,560 per-agent decisions of the three evaluation seeds
  (720 steps x 16 signals x 3 seeds).
- `training_log.csv` holds the 40 training episodes behind `q_tables.pkl`, with epsilon falling
  from 0.899 to 0.014.
- 1.2% of the evaluated decisions fell back to the round-robin rule, so the policy that was
  measured is the learned one.

One row does not reproduce: `random` draws its actions from the gymnasium action space, which the
evaluation seed does not seed, so a rerun draws different actions and lands on a different waiting
time. Every other row of `eval_summary.csv` (fixed-time, the four cyclic plans, Q-learning)
reproduces exactly: we re-ran all 21 runs on a Linux machine with libsumo 1.29 and got the same
numbers to the last digit, the random rows being the only exceptions. To make `random`
reproducible too, seed the action space in `evaluate.py` (`env.action_spaces(ts).seed(seed)`).

`member4/build_comparison.py` re-runs those checks and `member4/REPORT_member4.md` section 4.2
records what they do and do not prove. Headline numbers on the training demand (evaluation seeds
100-102): Q-learning 0.52 s mean waiting and 32.8 halting vehicles, against 6.91 s and 124.6 for
the network's default fixed-time program and 0.43 s / 34.7 for a hand-written 10 s cyclic plan.
Q-learning does not beat that cyclic plan on waiting time; section 4.5 of the report has the paired
tests.

## Running it here

`common.py` sets `LIBSUMO_AS_TRACI` and falls back to plain traci when libsumo cannot load, so the
same code runs with or without libsumo (about 6x slower without). If SUMO itself is blocked by an
application-control policy, `verify_setup` fails and no episode can run at all; the committed
results above are the record of the runs that were made, and `verify_setup` is the first command
to run on a new machine.
