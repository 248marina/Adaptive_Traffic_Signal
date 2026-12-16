<p align="center"><img src="../assets/header_comparison.gif" width="800"></p>

<h1 align="center">Evaluation and Comparison</h1>

<p align="center">Turns the result CSVs into the tables, paired tests and figures the report and the dashboard quote, and re-derives every published number.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Reads the evaluation CSVs written by the agents and by `evaluate_all.py`, builds the per-method and per-variant tables, runs the paired tests with Cohen's dz and a 95 % interval, draws the figures, then verifies its own output by recomputing every number from the source files.

**What it does not do.** It never trains a model and never runs a simulation. If a result file is missing, the row for that method is missing and the verification step says so.

## Files, in run order

| File | Purpose |
|---|---|
| `build_comparison.py` | reads every result CSV, writes the tables, the significance file and the data checks |
| `make_plots.py` | fig1 to fig6: training demand, scenarios, rank matrix, paired differences, demand scale, convergence |
| `convergence_and_cost.py` | rebuilds the convergence and compute-cost tables from the training logs |
| `verify_outputs.py` | re-derives every number in the tables; exits 0 only with ALL CHECKS PASSED |
| `check_route_files.py` | reports what a 3,600 s episode actually sees in each route file |
| `REPORT.md` | the comparison section as written for the report |

## Quick start

```bash
python comparison_analysis/build_comparison.py
python comparison_analysis/make_plots.py
python comparison_analysis/convergence_and_cost.py
python comparison_analysis/verify_outputs.py
python comparison_analysis/check_route_files.py
```

`build_comparison.py` prints one line per method, then `written to comparison_analysis/outputs/`. `verify_outputs.py` prints numbered sections of `ok` lines and ends with `ALL CHECKS PASSED`.

## Outputs

`outputs/` holds the tables (`comparison_by_method.csv`, `comparison_by_variant.csv`, `comparison_long.csv`, `improvement.csv`, `significance.csv`, `data_checks.csv`, `convergence.csv`, `compute_cost.csv`), the markdown version `tables.md` and the figures.

<p align="center"><img src="outputs/fig1_train_demand.png" width="70%"></p>

<p align="center"><img src="outputs/fig4_paired_diffs.png" width="70%"></p>

## Key findings

- PPO against the 10 s cycle: waiting time 5.0 % lower (p = 0.021), queue length 39 % lower (p = 3e-10), speed 24 % higher, throughput 0.56 % higher.
- PPO against the 5 s cycle: 4.3 % on waiting time at p = 0.051, not established; queue length and throughput are established.
- Q-learning against the 10 s cycle: waiting time 19.8 % worse, queue length 7.1 % better, speed 9.8 % higher.
- No data check fails: every source row is used and the 346 long rows match the 346 source rows.

## Gotchas

- Run it from the repository root; the paths are relative to it.
- `verify_outputs.py` is the gate. If it does not print `ALL CHECKS PASSED`, do not quote the tables.
- After a short training run or a `--quick` job the outputs in `qlearning_agent/outputs/` no longer match the committed ones and verification refuses. Restore them with `git checkout -- qlearning_agent/outputs`.
- `check_route_files.py` exists because two demand files look different but release the same vehicles in the first 3,600 s. Read it before comparing across demand files.

---

**Previous in the pipeline:** [qlearning_agent](../qlearning_agent/README.md) and [ppo_agent](../ppo_agent/README.md). **Next:** these numbers are quoted by [report](../report/README.md), [slides](../slides/README.md) and [dashboard](../dashboard/README.md). Back to the [main README](../README.md).
