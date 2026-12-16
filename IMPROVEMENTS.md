# Improvements log

Every change made in this review, why it was made, and how it was checked.
Nothing here changes the measured results: the experiments are the same, the packaging and the
missing pieces are what changed.

## 1. Reproducibility

| # | Change | Why | Check |
|---|---|---|---|
| 1 | Added a root `requirements.txt` with one consistent set of versions (SUMO 1.29.0 for `eclipse-sumo`, `libsumo`, `sumolib`, `traci`) | The repo had no root requirements file, and `requirements-qlearning.txt` mixed SUMO 1.20 and 1.29 packages, which cannot work together | Fresh Linux environment built from the new file; the whole pipeline runs (see `VERIFICATION.md`) |
| 2 | Rewrote `requirements-qlearning.txt` to match, and removed the `-e git+...@commit` line that pointed at another fork | Installing it pulled a different copy of the library over this repository | `pip install -r requirements-qlearning.txt` then `pip install -e .` succeeds |
| 3 | Added a root `evaluate_all.py` (one script, all methods, same seeds) | The project plan asks for exactly this: one script that runs fixed-time, Q-learning and PPO with the same settings and writes one comparison CSV. It did not exist; `comparison_analysis/` only aggregated CSVs that were already there | Runs end to end; its numbers reproduce comparison_analysis's aggregate table exactly |
| 4 | Every run now writes `results/run_manifest.json` with network, route, horizon, seeds, model path and SHA-256 checksums | So a reported number can be traced to the exact model file that produced it | Manifest written on each run |
| 5 | Added `run_checks.py`: one command that runs every check in the repository | "Make sure everything works" should be one command, not seven | Prints a pass/fail table (see `VERIFICATION.md`) |

## 2. Missing pieces from the plan

| # | Change | Why |
|---|---|---|
| 7 | `demo/` - local viewer (2D schematic and a 3D city, real replay, speed control, method switching, results tab) | Phase 2/3 require a demo with a GUI; the repo had none |
| 8 | `docs/REQUIREMENTS_MATRIX.md` - every Phase 2 and Phase 3 requirement mapped to its evidence and status | So a reader can see what is done, what is a team artifact and what is open, without asking |

| 9 | `qlearning_agent/tune_qlearning.py` - bounded sweep over five (alpha, gamma) pairs | Phase 3 asks role 2 to tune hyperparameters; there was no tuning script | Executed: `qlearning_agent/outputs/tuning_qlearning.csv`; best 0.503 s waiting at alpha 0.05, gamma 0.95 |
| 10 | `ppo_agent/tune_ppo.py` - bounded comparison of two learning rates, training and evaluating each | Phase 3 asks role 3 for extra training and tuning; only length, seed and demand set had been varied | Executed: `ppo_agent/outputs/tuning_ppo.csv`; lr 3e-4 -> 0.358 s, lr 1e-3 -> 0.394 s on a 600 s episode |

### Limits of the tuning work (stated, not hidden)

* Both studies are **bounded**: five Q-learning configurations over three 600 s episodes, and two PPO
  learning rates over 6 000 timesteps on a 600 s horizon. They prove the path runs and give a direction;
  they are not a full grid and they do not replace the committed 300k/600k models.
* **A counterfactual XAI method is not implemented.** Phase 3 role 2 asks for permutation importance *or*
  counterfactual; permutation importance and the surrogate tree are implemented and run, so the
  requirement is met by that choice. A counterfactual method would be an addition.
* **The 300k/600k PPO models are the team's runs.** They were verified for internal consistency, not
  retrained here.

## 3. Repository hygiene

| # | Change | Why |
|---|---|---|
| 10 | Removed 34 committed `__pycache__/*.pyc` files and `.DS_Store` | Generated files do not belong in git; `.gitignore` already listed them |
| 11 | Extended `.gitignore` (build output, editor folders, generated CSVs, logs) | Prevents the same noise coming back |
| 12 | Added a README to every part (`demo/`, `report/`, `slides/`, and the root) and expanded the existing member READMEs | Each part should explain itself in its own folder |
| 13 | Updated `qlearning_agent/README.md`: it said SUMO was blocked and no real results existed, which is no longer true | A stale limitation is worse than no limitation |

## 4. Documentation accuracy

| # | Change | Why |
|---|---|---|
| 14 | Root README rewritten: project identity, structure, install, per-part commands, results, protocol, limitations | It listed only members 2-4, had Windows-only commands and no evaluation protocol |
| 15 | `results/README.md` and `VERIFICATION.md` added | The measured tables and the evidence behind "everything works" are now written down |

## What was **not** changed

* No training run, model, Q-table or result CSV was overwritten or retuned to look better.
* `sumo_rl/` is the upstream library and was left as it is.
* Nothing was pushed to GitHub. The delivery is a clean copy to upload yourself.
