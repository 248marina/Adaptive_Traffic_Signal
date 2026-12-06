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

## Real results

The SUMO executable and Libsumo DLL are currently blocked by this Windows Application Control policy, so no real simulation or result table is available in this environment. The result table and limitations must be updated only after a command run that starts SUMO successfully.
