# Member 4: evaluation and comparison

Role 4 of the project plan: evaluate the two techniques (Q-learning from `qlearning_agent/`,
PPO from `ppo_agent/`) on the same settings, and produce the comparison tables, the plots
and the report section.

This folder does not train or simulate anything. It reads the result files that already
exist in `qlearning_agent/outputs/` and `ppo_agent/outputs/`, checks them, unifies them into one
table, and produces the aggregates, the tests and the figures. That keeps the comparison
reproducible on any machine, with or without SUMO installed.

## Files

| File | Purpose |
|---|---|
| `build_comparison.py` | Loads both members' result CSVs, runs the data checks, writes every table in `outputs/`. |
| `make_plots.py` | Draws the five report figures from the tables. |
| `verify_outputs.py` | Independent second pass: re-reads the source CSVs and proves every number in the tables traces back to them. |
| `check_route_files.py` | Prints how many vehicles each demand file releases in a 3600 s episode (this is why `4x4c1c2` counts as the training demand). |
| `convergence_and_cost.py` | Learning-curve comparison on a common x axis (agent-steps) and the training/evaluation time table: `fig6_convergence.png`, `convergence.csv`, `compute_cost.csv`. |
| `REPORT_comparison_analysis.md` | The report-ready evaluation and comparison section, with the tables and the honest reading. |
| `outputs/` | Generated tables (`*.csv`, `tables.md`) and figures (`fig*.png`). |

## Run it

Python 3.10+ with `pandas`, `matplotlib` and `scipy`. Run from the repository root, in the
project virtual environment.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python.exe comparison_analysis\build_comparison.py
.\.venv\Scripts\python.exe comparison_analysis\make_plots.py
.\.venv\Scripts\python.exe comparison_analysis\convergence_and_cost.py
.\.venv\Scripts\python.exe comparison_analysis\verify_outputs.py
.\.venv\Scripts\python.exe comparison_analysis\check_route_files.py
```

Linux / macOS:

```bash
python comparison_analysis/build_comparison.py
python comparison_analysis/make_plots.py
python comparison_analysis/convergence_and_cost.py
python comparison_analysis/verify_outputs.py
python comparison_analysis/check_route_files.py
```

`verify_outputs.py` exits 0 only when every number in the tables matches the source files.

## What the pipeline expects from the other members

`qlearning_agent/outputs/eval_summary.csv` and `generalization_summary.csv`:

```
method,seed,mean_waiting,mean_queue,mean_total_waiting,mean_speed,throughput,final_backlogged
```

`ppo_agent/outputs/eval_<model>[_<route>][_x<scale>].csv` (one file per model and demand):

```
method,model,[route],[scale],seed,mean_waiting,mean_queue,mean_total_waiting,mean_speed,throughput,final_backlogged,[eval_time_s]
```

Missing `route` means the training demand (`4x4c1c2c1c2`); missing `scale` means 1.0.
`eval_summary_ppo.csv` is the one file in qlearning_agent's column format; it is read as the
first PPO model (`ppo_4x4_300000`, training seed 42, training demand).

## Adding a run

1. Produce the CSV with the existing scripts (`qlearning_agent/evaluate.py`, `ppo_agent/eval_ppo.py`)
   or by hand in the same format.
2. Drop it in the matching `outputs/` folder.
3. Rerun `build_comparison.py`, then `make_plots.py`, then `verify_outputs.py`.

New demand patterns or traffic levels go in the `SCENARIOS` table at the top of
`build_comparison.py`. A route/scale pair that is not in that table stops the build with an
error rather than being silently dropped, so a new run cannot disappear from the comparison.

## Conventions

- **scenario** = one demand pattern (route file plus SUMO `--scale`).
- **variant** = one trained model (the Q-table, or one PPO `.zip`).
- **method** = the technique family: `fixed-time`, `cyclic-5s`, `cyclic-10s`, `cyclic-15s`,
  `cyclic-30s`, `random`, `q-learning`, `ppo300k-single`, `ppo600k-single`, `ppo600k-multi`.
- `std` is the sample standard deviation (`ddof=1`) over evaluation seeds; a single run has
  no standard deviation and is marked `n/a`.
- Significance uses a **paired** t-test on the evaluation seeds: ten (100-109) on the training
  demand, five (100-104) at the other traffic levels. The evaluation seed is the same demand
  realisation for every method, which is what makes pairing valid.

## What is tracked in git and why

`qlearning_agent/outputs/*.csv`, `qlearning_agent/outputs/q_tables.pkl` and `ppo_agent/outputs/*` are kept in the
repository on purpose: they are the evidence behind every table in this folder, and
`build_comparison.py` reads them instead of re-running SUMO. Without them this folder cannot be
reproduced on a machine that has no simulator, and the numbers in the report could not be checked.
They are large, and that is the trade-off we chose.

`.gitignore` keeps out what is regenerated or machine-specific: `.venv/`, `__pycache__/`, `*.pyc`,
`.DS_Store`, `*.egg-info/`. It does not untrack anything that is already committed, so the
`__pycache__` and `sumo_rl.egg-info` files that are in the history stay there; removing them is a
separate cleanup that touches every member's folders.

## Notes and limits

- Every row reproduces, `random` included: `qlearning_agent/evaluate.py` seeds the action-space samplers
  from the evaluation seed. Before that fix the `random` rows were the only ones that drifted on a
  rerun; the whole table was re-run on another machine and matches to the last digit.
- The seed counts differ by scenario on purpose: ten seeds where the headline comparison is
  tested, five at the other traffic levels, three on the other demand files. The report says so
  wherever it quotes them, and `build_comparison.py` accepts any contiguous run of seeds starting
  at 100, so adding seeds is a config change in `qlearning_agent/config.py` plus more `eval_ppo.py` runs.
- `4x4c1c2.rou.xml` and `4x4c1c2c1c2.rou.xml` release the same 9600 vehicles inside a 3600 s
  episode (`check_route_files.py`), so a run on either is counted as the training demand.
- `4x4c1.rou.xml` uses `probability="0.35"` flows, so its demand is stochastic. Two
  controllers on that route do not see exactly the same vehicles, which weakens the
  comparison there; `4x4c2` and the training demand are deterministic.
- The pipeline trusts the CSVs as the record of a run. `data_checks.csv` says what evidence
  backs that trust (see the report, section 2); it cannot prove a run happened, only that the
  files are internally consistent and consistent with the models on disk.
