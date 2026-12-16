# Requirements matrix: Phase 2 and Phase 3

Each requirement from the project plan, the evidence that answers it in this repository, and its honest
status. **Executed** means the command was run in this review and its output is in `VERIFICATION.md`.
**Team artifact** means the file exists and was verified for internal consistency, but it was produced by the
team, not re-run here. **Open** means it is not done.

## Phase 2 (the six roles)

| # | Requirement | Evidence | Status |
|---|---|---|---|
| 1 | Environment installed and working, SUMO_HOME, `agents / state / action / reward` table | `traffic_env.py`, `sumo_setup.py`, `check_obs.py`, README section "Role 1" | Executed (`check_obs.py`: 16 agents, state 11, 2 phases) |
| 1 | One shared network, same `num_seconds` and route file for everyone | `traffic_env.py` is the only place they are defined; every member imports it | Executed |
| 2 | Q-learning trained, reward logged per episode | `qlearning_agent/train_qlearning.py`, `qlearning_agent/outputs/training_log.csv` (40 episodes) | Team artifact, verified by `comparison_analysis/verify_outputs.py` |
| 2 | Second XAI method (permutation or counterfactual) | `qlearning_agent/explain_xai.py` (permutation importance, surrogate tree) | Executed (`qlearning_agent.run_all --quick`) |
| 2 | XAI examples and interpretation | `qlearning_agent/outputs/xai_summary.txt`, `xai_*.png` | Executed |
| 3 | PPO trained and saved, learning curve | `ppo_agent/train_ppo.py`, 7 models, `progress_*.csv`, `learning_curves_single.png` | Team artifact, verified (`convergence_and_cost.py`) |
| 3 | Writes which of the 16 junctions share the policy | `ppo_agent/README.md`, "Agent definition" | Team artifact |
| 4 | Evaluation script: same seeds and settings, one CSV | `evaluate_all.py` | Executed (12 episodes, 4 methods, seeds 100-102) |
| 4 | Comparison tables, plots, analysis of who is better | `comparison_analysis/`, `comparison_analysis/REPORT.md`, `results/comparison_summary.csv` | Executed (`build_comparison`, `make_plots`, `verify_outputs`) |
| 5 | SHAP on the PPO model, plots and interpretation | `explainability/shap_ppo.py`, `explainability/results/shap/*` | Team artifact; the policy copy was re-validated here (`validate_policy`, 1.4e-16) |
| 6 | Fixed-time baseline on the 4x4 grid | `qlearning_agent/evaluate.py` (`fixed-time`), `evaluate_all.py` | Executed |
| 6 | Report, organised code, `requirements.txt`, README per part | `report/`, `README.md`, folder READMEs, `requirements.txt` | Done in this review |
| 6 | Demo (2 agents, live or recorded, GUI optional) | `demo/` (16 junctions, recorded replay, local viewer) | Executed (opened in a real browser) |

## Phase 3 (the six roles, second round)

| # | Requirement | Evidence | Status |
|---|---|---|---|
| 1 | Review the environment, fix problems, prepare it for the final experiments | `traffic_env.py`, `check_obs.py`, `run_checks.py`; the install and version conflicts were fixed in this review (`IMPROVEMENTS.md` items 1-2) | Executed |
| 2 | Improve Q-learning, tune hyperparameters | `qlearning_agent/tune_qlearning.py` + `qlearning_agent/outputs/tuning_qlearning.csv` (5 alpha/gamma pairs, 3 short episodes each, greedy evaluation on seed 100) | Executed (bounded): best 0.503 s waiting / 30.8 stopped at alpha 0.05, gamma 0.95; short horizon, so indicative only |
| 2 | Complete the second XAI method (permutation **or** counterfactual) | `qlearning_agent/explain_xai.py`: permutation importance + surrogate tree, outputs in `qlearning_agent/outputs/` | Executed: the plan accepts either method, and permutation importance is implemented and run. A counterfactual method would be an extra, not a missing requirement |
| 3 | Improve PPO, extra training runs, tuning | 7 committed runs (300k/600k, single and multi-demand, seeds 42/1/2) verified consistent, plus `ppo_agent/tune_ppo.py` + `ppo_agent/outputs/tuning_ppo.csv` (two learning rates, 6k timesteps each, trained and evaluated) | Executed (bounded): lr 3e-4 -> 0.358 s / 28.4 stopped, lr 1e-3 -> 0.394 s / 30.3 on a 600 s episode. Extra training runs are the team's committed artifacts |
| 4 | Final evaluation against fixed-time with multiple seeds, analysis | `evaluate_all.py` + `results/`, `comparison_analysis/significance.csv` (paired t-tests), `improvement.csv` | Executed |
| 5 | Complete SHAP, analyse decisions, final plots and interpretations | `explainability/results/shap/*`, `explainability/RESULTS.md` | Team artifact, policy copy re-validated here |
| 6 | Merge code and results, write the report, prepare the presentation and the demo, verify the project works | `evaluate_all.py`, `report/`, `slides/`, `demo/`, `run_checks.py`, `VERIFICATION.md` | Executed |

## What this means for the submission

Every Phase 2 requirement is answered by something that runs. In Phase 3 the environment, the unified
evaluation, the report, the deck, the demo and both bounded tuning studies are executed. What remains
limited, and is stated as limited rather than implied complete:

1. **The tuning studies are bounded.** Five Q-learning configurations over three 600 s episodes, and two
   PPO learning rates over 6 000 timesteps. They show the direction and prove the path runs; they are not
   a full grid and they do not replace the committed 300k/600k models.
2. **The counterfactual XAI method is not implemented.** The plan asks for permutation importance *or*
   counterfactual, so the requirement is met by the permutation path that exists; a counterfactual method
   would be an addition, not a gap in the requirement.

No reported number comes from a run that does not exist.
