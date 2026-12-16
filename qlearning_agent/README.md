<p align="center"><img src="../assets/header_qlearning.gif" width="800"></p>

<h1 align="center">Q-Learning Agent</h1>

<p align="center">One Q-table per junction, epsilon-greedy over the 11-value state, plus the surrogate explanations of what it learned.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Trains one tabular Q-learning agent per junction, tunes epsilon and the learning rate on a short budget, evaluates the result on the same seeds and metrics as every other controller, and builds a surrogate model of the learned Q-table so the policy can be described in words. The fixed-time and cyclic baselines this agent is measured against are built here too.

**What it does not do.** No PPO training, no comparison tables (that is [comparison_analysis](../comparison_analysis/README.md)), no report and no dashboard. Those read the files this folder writes.

## Files, in run order

| File | Purpose |
|---|---|
| `config.py` | paths, episode length, epsilon schedule, seeds |
| `common.py` | shared helpers: state encoding, metric extraction, seed handling |
| `coarse_encode.py` | coarsens the continuous observation into hashable Q-table keys |
| `train_qlearning.py` | training loop, one Q-table per junction, writes the tables and the training log |
| `tune_qlearning.py` | bounded epsilon and learning-rate sweep on a short budget |
| `evaluate.py` | evaluates a trained set of Q-tables on the evaluation seeds |
| `run_all.py` | runs the whole chain; `--quick` for a short smoke run |
| `explain_xai.py` | surrogate tree and permutation importance over the decision log |
| `plot_results.py` | training curves, comparison bars, queue time series, XAI plots |
| `verify_setup.py` | checks that the environment and the agent agree on state and action shape |
| `test_checks.py` | five behavioural tests over the saved Q-tables and the decision log |

## Quick start

```bash
python -m qlearning_agent.verify_setup
python -m qlearning_agent.run_all --quick
python -m qlearning_agent.test_checks
python -m qlearning_agent.plot_results
```

`verify_setup` prints `verify_setup.py: PASS`. `run_all --quick` finishes in under ten seconds. `test_checks` prints five `PASS` lines. `plot_results` prints `plots created`. A full run is `python -m qlearning_agent.run_all`, 40 training episodes per junction.

## Outputs

Everything lands in `outputs/`. The two files the rest of the project reads are `eval_summary.csv` (per-seed metrics) and `decision_log.csv` (one row per decision). `q_tables.pkl` holds the trained tables.

<p align="center"><img src="outputs/training_curves.png" width="70%"></p>

<p align="center"><img src="outputs/xai_focus_importance.png" width="70%"></p>

## Key findings

- The learned policy reaches 0.518 s of average waiting time and 32.6 stopped vehicles, against 6.895 s and 124.3 for the SUMO default.
- It is 19.8 % worse than the 10 s cyclic plan on waiting time, but better on queue length (7.1 %) and speed (9.8 %).
- Epsilon falls from 0.899 to 0.014 over the run, and the agent keeps a 1.1 % round-robin fallback so it never stops exploring entirely.
- The decision log holds 115,200 rows: 720 decisions x 16 junctions x 10 seeds.

## Gotchas

- Pass `--libsumo` to anything that steps the simulator. It is about twelve times faster than traci.
- Training and evaluation both need SUMO and the editable install of `sumo_rl` from the repository root.
- `run_all --quick` overwrites `outputs/` with the short run. Restore the committed files with `git checkout -- qlearning_agent/outputs` before rebuilding the comparison tables.
- `q_tables.pkl` is a pickle of numpy arrays, so it needs the same numpy major version that wrote it.
> [!NOTE]
> On Windows, if Application Control or a Group Policy blocks `.venv\Scripts\pip.exe` (`Program 'pip.exe' failed to run ... An Application Control policy has blocked this file`), use `python -m pip` instead: `python -m pip install -r requirements.txt`. Use `python -m pip` for every pip command, and `python -m <module>` for any other blocked console script in `.venv\Scripts`. It is a policy on the machine, not a problem in this repository.

---

**Next in the pipeline:** these results feed [comparison_analysis](../comparison_analysis/README.md); the PPO side is [ppo_agent](../ppo_agent/README.md). Back to the [main README](../README.md).
