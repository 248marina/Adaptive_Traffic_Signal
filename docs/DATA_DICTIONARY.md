# Data dictionary

Every result file in the repository, and what each column means. All of them are produced by
scripts in this repository; none is typed by hand. `comparison_analysis/verify_outputs.py` re-reads the source
files and fails if a number in `comparison_analysis/outputs/` does not trace back to them.

Metric definitions, in one place (from `sumo_rl/environment/env.py`, identical for both techniques):

| metric | definition | better |
|---|---|---|
| `mean_waiting` | mean over the episode of the mean, over the vehicles in the network, of `traci.vehicle.getWaitingTime`: the time the vehicle has been standing continuously (speed < 0.1 m/s). It resets when the vehicle moves, so it is a current stop time, not a trip delay | lower |
| `mean_queue` | mean number of halting vehicles per step | lower |
| `mean_total_waiting` | mean over the episode of the summed waiting time of all vehicles (vehicle-seconds) | lower |
| `mean_speed` | mean vehicle speed, m/s | higher |
| `throughput` | vehicles that arrived during the episode | higher |
| `final_backlogged` | vehicles still waiting to enter the network at the end of the episode | lower |

`mean_waiting` only counts vehicles already inside the network, so a controller that keeps
vehicles from entering can look good on it. That is why every table carries throughput and
`final_backlogged` next to it.

Seeds: evaluation seeds 100-109 on the training demand (100-104 at the other traffic levels,
100-102 on the other demand files) fix the demand realisation, so the same seed means the same
traffic for every controller and runs can be paired. Training seeds are 10-90 for Q-learning and
1, 2 (or 42 for the first PPO run) for PPO, and never overlap with evaluation seeds.

## qlearning_agent/outputs/

| file | one row per | columns |
|---|---|---|
| `eval_summary.csv` | controller x evaluation seed, training demand | `method` (`fixed-time`, `cyclic-5s`, `cyclic-10s`, `cyclic-15s`, `cyclic-30s`, `random`, `q-learning`), `seed`, then the six metrics above |
| `eval_timeseries.csv` | decision step of one episode | `method`, `seed`, `sim_time` (s), `system_total_stopped` (halting vehicles at that step), `system_mean_waiting_time` (s at that step). `eval_summary.csv` is the mean of this file |
| `generalization_summary.csv` | route x traffic level x controller | `route` (`4x4c1`, `4x4c2`, or the training demand `4x4c1c2c1c2`), `method`, `scale` (SUMO `--scale`: 0.8, 1.0 or 1.2), `seed`, six metrics |
| `training_log.csv` | training episode (40 of them) | `episode`, `seed` (training seed used that episode), `total_reward` (sum of the 16 agents' rewards), `mean_waiting_time`, `mean_total_stopped` (sampled every 6 steps during training), `final_arrived`, `epsilon`, `average_qtable_size` (mean number of states in the 16 tables) |
| `decision_log.csv` | agent x decision, Q-learning evaluation (115,200 rows) | `agent` (junction id), `seed`, `sim_time`, `current_phase`, `action` (phase requested next), `requested_change` (1 if `action` != `current_phase`), `state_seen` (1 if the table had a learned value for this state, 0 if the round-robin fallback was used), `state_0` ... `state_9` (the table key: phase index, min-green flag, 8 density/queue bins on a 0-9 scale), `q_0`, `q_1` (the Q-values read from the table) |
| `xai_summary.txt` | junction | surrogate fidelity, majority baseline, depth-8 fidelity, change fidelity, top-3 features, and a `LOW-FIDELITY (do not trust)` marker where the surrogate is too weak to explain |
| `*.png` | - | training curve, comparison bars, queue time series, generalisation, and the four XAI figures |

## ppo_agent/outputs/

| file | one row per | columns |
|---|---|---|
| `eval_<model>[_<route>][_x<scale>].csv` | evaluation seed of one model on one scenario | `method` (`ppo`), `model` (`ppo_4x4_300000_s1` ...), `route` (absent = training demand `4x4c1c2c1c2`), `scale` (SUMO `--scale`, absent = 1.0), `seed`, six metrics, `eval_time_s` (wall time of that episode) |
| `eval_summary_ppo.csv` | evaluation seed of the first PPO model (300k, training seed 42) on the training demand | the same column layout as the Q-learning summary: `method`, `seed`, six metrics, `eval_time_s` |
| `progress_<tag>.csv` | PPO rollout chunk | `timesteps` (agent-steps so far), `route` (demand file used in that chunk), `ep_rew_mean`, `ep_len_mean`, `elapsed_s` (wall time) |
| `convergence_summary.csv` | training run | `run`, `total_timesteps`, `first_ep_rew`, `final_ep_rew_last10`, `best_ep_rew`, `timesteps_to_90pct_of_improvement` (`n/a (demand changes)` for the multi-demand runs) |
| `training_time.txt` | training run | `key=value` lines; the `tag=` line is the one `comparison_analysis/convergence_and_cost.py` reads (`tag`, `timesteps`, `seconds`, `seed`, `lr`, `n_steps`, `routes`, `train_time_s`). The untagged lines are the early smoke tests |
| `learning_curves_*.png` | - | `plot_learning.py` output |

Model names: `<timesteps>_s<training seed>`, `_multi` = trained on three demand files in turn,
`ppo_4x4_300000` without a suffix = the first run, training seed 42.

## comparison_analysis/outputs/

| file | one row per | columns |
|---|---|---|
| `comparison_long.csv` | run (model x evaluation seed) | `scenario` (`train`, `4x4c1`, `4x4c2`, `x0.8`, `x1.2`), `method`, `variant` (the trained model or controller), `train_seed`, `eval_seed`, six metrics, `source_file` (the file the row came from) |
| `comparison_by_method.csv` | scenario x method | `n_runs`, `n_models`, `eval_seeds`, then for each metric `_mean`, `_std`, `_min`, `_max`, `_std_models` |
| `comparison_by_variant.csv` | scenario x method x variant | same columns, one row per trained model |
| `improvement.csv` | scenario x method | the means, plus `*_vs_fixed_pct` and `*_vs_best_cyclic_pct` for every metric, and `best_cyclic_baseline` (which cyclic plan was the best on waiting time in that scenario) |
| `significance.csv` | contrast x metric | `n_pairs` (3), `mean_a`, `mean_b`, `diff`, `pct_change`, `t`, `p` (paired t-test on the evaluation seeds), `cohen_dz`, `ci95_low`, `ci95_high`, `seeds`, `scenario`, `metric`, `contrast`, `test`, `note` |
| `convergence.csv` | training run | `run`, `measure` (what the curve measures), `total_agent_steps`, `agent_steps_to_90pct` (same rule as `ppo_agent/plot_learning.py`), `note` |
| `compute_cost.csv` | trained model | `technique`, `model`, `training_agent_steps`, `training_time_s` (`not recorded` for Q-learning), `eval_time_per_episode_s` |
| `data_checks.csv` | check | `check`, `detail`, `result` (`PASS`, `WARN`, `NOTE`; a `FAIL` stops `verify_outputs.py`) |
| `tables.md` | - | the markdown tables of `comparison_analysis/REPORT.md`, generated so the report and the CSVs cannot drift apart |
| `fig*.png` | - | the six report figures |

`_std` is the sample standard deviation over runs (`ddof=1`); a single run has none and is written
`n/a`. `_std_models` is the standard deviation of the per-model means and exists only when a
method has more than one model; it separates training-seed spread from evaluation noise.

## explainability/results/shap/<tag>/

`<tag>` is `single_s1`, `single_s2`, `multi_s1` or `multi_s2`: the PPO model being explained
(the PPO models `ppo_4x4_300000_s1`, `_s2`, `ppo_4x4_600000_s1_multi`, `_s2_multi` in `ppo_agent/outputs/`).

| file | one row per | columns |
|---|---|---|
| `decisions.csv` | agent decision in the evaluated episodes (34,560 rows) | `seed`, `sim_time`, `agent`, `action` (phase chosen), `p_phase1` (the policy's probability for phase 1), `phase_is_0`, `phase_is_1`, `min_green_passed` (1 = the action takes effect; sumo-rl ignores it before that), `density_ph0_laneA/B`, `density_ph1_laneA/B`, `queue_ph0_laneA/B`, `queue_ph1_laneA/B`, `current_phase`, `switched` |
| `shap_<target>.csv` | explained decision (400 per model and target) | the 11 features above plus `p_target`. A cell is that feature's SHAP value in probability units |
| `importance_<target>.csv` | feature | mean absolute SHAP value (the first column is the feature name) |
| `tests.json`, `tests.txt` | model | tests A-E: additivity gap, ranking stability (Spearman, background size and held-out seed), faithfulness ratio (top-3 vs bottom-3 shuffle), direction (Spearman of feature value against its SHAP), rule agreement; plus `switch_rate` and `n_real` (decisions where min-green had passed) |
| `shap_*.png` | - | bar, beeswarm, waterfall and dependence plots per target |
| `compare_models.csv` (in `results/shap/`) | model x target | `share_density`, `share_queue`, `share_phase` (share of the total absolute SHAP value), `switch_rate`, `rule_agreement`, `faith_ratio`, `rank_spearman_seed` |

Targets: `phase1` = P(the policy picks green phase 1); `switch` = P(the light changes to the other
green phase). Feature names: in all 16 junctions green phase 0 serves lanes 0 and 1 and green phase
1 serves lanes 2 and 3, so `ph0_laneA/B` are the lanes of phase 0 and `ph1_laneA/B` those of
phase 1.

## Routing files (inputs, not results)

`comparison_analysis/check_route_files.py` prints how many vehicles each `sumo_rl/nets/4x4-Lucas/*.rou.xml`
releases in the first 3600 s. `4x4c1c2.rou.xml` and `4x4c1c2c1c2.rou.xml` release the same 9600
vehicles in that window, which is why `build_comparison.py` treats `4x4c1c2` as an alias of the
training demand. `4x4c1.rou.xml` uses `probability="0.35"` flows, so its demand is stochastic and
two controllers do not see exactly the same vehicles there.
