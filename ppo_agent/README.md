<p align="center"><img src="../assets/header_ppo.gif" width="800"></p>

<h1 align="center">PPO Agent</h1>

<p align="center">One neural policy shared by all 16 junctions, trained with stable-baselines3: the runs, models and learning curves behind the headline result.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Trains a single PPO policy that every junction uses, so the grid is one agent with one set of weights instead of sixteen separate learners. It holds the training script, the evaluation script, a bounded hyper-parameter search, the saved models and the learning curves.

**What it does not do.** It does not build the comparison tables or the significance tests, and it does not explain the policy. The tables are in [comparison_analysis](../comparison_analysis/README.md); the explanations are in [explainability](../explainability/README.md).

## Files, in run order

| File | Purpose |
|---|---|
| `train_ppo.py` | trains the shared policy; `--libsumo`, `--cycles` and `--train-routes` set speed and demand |
| `tune_ppo.py` | bounded learning-rate search, two short runs |
| `eval_ppo.py` | evaluates a saved model on a chosen route file or traffic scale |
| `plot_learning.py` | learning curves and the per-run summary, including the step where each run reaches 90 % of its improvement |
| `models/` | nine saved policies: 300k and 600k steps, single and multi-demand, plus the two tuning runs |
| `outputs/` | per-seed evaluation CSVs, learning curves, convergence summary |

## Quick start

Training needs one extra file, because `supersuit` is only used here:

```bash
python -m pip install -r requirements-ppo.txt
```

```bash
python -m ppo_agent.train_ppo --timesteps 5000 --seconds 1000 --libsumo
python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo
python -m ppo_agent.plot_learning
```

The smoke run takes about twenty seconds and prints `Training time: 22.9 s`. `eval_ppo` prints the four metrics and writes `outputs/eval_ppo_4x4_300000_s1.csv`. `plot_learning` prints one line per run with its 90 % step. The full runs are 300,000 steps on one demand pattern (about fifteen minutes) and 600,000 steps across three demand files in twelve chunks (about thirty minutes).

## Outputs

`outputs/` holds one `eval_*.csv` per model, demand file and traffic scale, plus the learning curves and `convergence_summary.csv`. `models/` holds the zips.

<p align="center"><img src="outputs/learning_curves_single.png" width="70%"></p>

<p align="center"><img src="outputs/learning_curves_multi.png" width="70%"></p>

## Key findings

- The shared policy reaches 0.410 s of average waiting time and 21.4 stopped vehicles, the best row in the comparison on both.
- Against the 10 s cycle: waiting time 5.0 % lower (p = 0.021), queue length 39 % lower (p = 3e-10), speed 24 % higher, throughput 0.56 % higher.
- Against the 5 s cycle the waiting-time edge is 4.3 % at p = 0.051, which is not established. The queue-length and throughput edges are.
- The 600k models are not better than the 300k one on the training demand: extra training does not buy waiting time here.
- `--libsumo` takes training from about 27 to about 325 timesteps per second.

## Gotchas

- Training needs `supersuit`, which lives in `requirements-ppo.txt`, not in `requirements.txt`. It pulls in `tinyscaler`, a C extension with Windows wheels only up to Python 3.12, so use Python 3.11 or 3.12 for training on Windows. Evaluation, the checks and everything else do not need it.
- Always pass `--libsumo` unless you are debugging the socket path; without it the same run takes hours.
- `--cycles 4 --train-routes` expects three route files. A different count changes what "multi-demand" means for that run.
- Model zips are not portable across stable-baselines3 major versions.
- If a build step stops with a `UnicodeDecodeError` and a `charmap` codec on Windows, set `$env:PYTHONUTF8="1"` and run the pip command again.
- Training needs SUMO and the editable install; evaluation needs those plus the model zip.
> [!NOTE]
> On Windows, if Application Control or a Group Policy blocks `.venv\Scripts\pip.exe` (`Program 'pip.exe' failed to run ... An Application Control policy has blocked this file`), use `python -m pip` instead: `python -m pip install -r requirements.txt`. Use `python -m pip` for every pip command, and `python -m <module>` for any other blocked console script in `.venv\Scripts`. It is a policy on the machine, not a problem in this repository.

---

**Next in the pipeline:** the models are explained in [explainability](../explainability/README.md) and scored in [comparison_analysis](../comparison_analysis/README.md). Back to the [main README](../README.md).
