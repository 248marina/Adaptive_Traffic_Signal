<p align="center"><img src="../assets/header_results.gif" width="800"></p>

<h1 align="center">Results</h1>

<p align="center">The re-evaluation tables and the run manifest that records how they were produced: the raw material for every number in the report, the slides and the dashboard.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Holds the output of `evaluate_all.py`: one long table with a row per run, one summary table with a row per method, and a manifest that records the settings and the SHA-256 of the Q-table and the PPO model that produced them. The manifest is what makes the numbers traceable to a specific pair of artefacts.

**What it does not do.** It does not compute significance tests or figures. Those are in [comparison_analysis](../comparison_analysis/README.md), which reads these files.

## Files, in run order

| File | Purpose |
|---|---|
| `comparison_long.csv` | one row per run: method, model, route, scale, seed and the five metrics |
| `comparison_summary.csv` | one row per method: mean and spread of each metric |
| `run_manifest.json` | settings, seeds, and the SHA-256 of the Q-table and the PPO model used |

## Quick start

```bash
python evaluate_all.py --libsumo --seeds 100 101 102 --seconds 3600
```

Twelve episodes in about forty seconds on a laptop, one line per method and seed, then `written to results`. Without `--libsumo` the same run takes minutes instead of seconds.

## Outputs

`comparison_long.csv` and `comparison_summary.csv`, both rewritten by the command above, and `run_manifest.json`.

<p align="center"><img src="../comparison_analysis/outputs/fig2_scenarios.png" width="70%"></p>

## Key findings

- On the training demand: fixed-time 6.895 s of average waiting time, cyclic 10 s 0.432 s, Q-learning 0.518 s, PPO 0.410 s.
- The summary table is the source for every results table in the report, the slides and the dashboard.

## Gotchas

- The metrics are: `mean_waiting` (average stop time per vehicle in seconds), `mean_queue` (average number of stopped vehicles), `mean_speed` (m/s), `mean_throughput` (vehicles that arrived), `final_backlogged` (vehicles still in the network at the end).
- `--seeds` changes which evaluation seeds run. The published tables use ten seeds, 100 to 109.
- Re-running here rewrites committed files. If you only want to look, read them; if you want the published numbers back, `git checkout -- results`.

---

**Previous in the pipeline:** the models come from [qlearning_agent](../qlearning_agent/README.md) and [ppo_agent](../ppo_agent/README.md). **Next:** [comparison_analysis](../comparison_analysis/README.md) turns these files into tables. Back to the [main README](../README.md).
