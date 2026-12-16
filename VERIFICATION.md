# Verification: what was actually executed

Environment used for every check below: Linux, Python 3.10, `eclipse-sumo` / `libsumo` 1.29.0,
`stable-baselines3` 2.9.2, `supersuit` 3.11.0, `shap` 0.49.1, `torch` 2.14.1 (CPU), `gymnasium` 1.4.0,
`pettingzoo` 1.27.0. The repository was installed with `pip install -e .`.

| # | Command | Result |
|---|---|---|
| 1 | `python check_obs.py` | PASS - 16 agents, state of 11 values, 2 green phases, 4 lanes per junction |
| 2 | `python -m qlearning_agent.verify_setup` | PASS - environment builds, libsumo loads, every agent reports state shape (11,) and 2 actions |
| 3 | `python -m qlearning_agent.test_checks` | PASS 5/5 - distinct epsilon objects, epsilon decays, Q-tables non-empty, fixed-time baseline deterministic across runs, no NaN in the decision log |
| 4 | `python -m qlearning_agent.run_all --quick` | PASS - training, evaluation, XAI and plots all run; all 15 expected output files written |
| 5 | `python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --seeds 100 --seconds 600 --libsumo` | PASS - episode runs, metrics CSV written |
| 6 | `python -m explainability.validate_policy --model ppo_agent/models/ppo_4x4_300000_s1.zip --expected ppo_agent/outputs/eval_ppo_4x4_300000_s1.csv` | PASS - the numpy policy copy reproduces member 3's published evaluation, max relative difference 1.4e-16 |
| 7 | `python -m comparison_analysis.build_comparison` | PASS - unified table rebuilt from the member CSVs |
| 8 | `python -m comparison_analysis.make_plots` | PASS - five figures written |
| 9 | `python -m comparison_analysis.convergence_and_cost` | PASS - convergence and compute-cost tables rebuilt from the training logs |
| 10 | `python -m comparison_analysis.verify_outputs` | PASS - "ALL CHECKS PASSED"; every table number re-derived from the source CSVs |
| 11 | `python evaluate_all.py --libsumo --seeds 100 101 102 --seconds 3600` | PASS - 12 episodes, one CSV, one manifest; reproduces member 4's aggregate table |
| 12 | `python demo/build_network.py` | PASS - 32 nodes, 40 edges, 16 traffic lights, 2 green phases each |
| 13 | `python demo/record_replay.py --method {fixed-time,q-learning,ppo} --seconds 1200` | PASS - 121 frames per method, written to `demo/data/` |
| 14 | `python demo/build_results.py` | PASS - results data file rebuilt from the comparison CSV |
| 15 | Open `demo/index.html` in Chrome | PASS - page renders, canvas draws, method switching, timeline and tabs work; screenshots inspected |

## The unified comparison, as measured here

| Method | Waiting (s) | Stopped vehicles | Speed (m/s) | Throughput |
|---|---|---|---|---|
| fixed-time | 6.906 | 124.6 | 6.22 | 9290 |
| cyclic-10s | 0.426 | 34.7 | 7.65 | 9334 |
| q-learning | 0.520 | 32.8 | 8.37 | 9362 |
| ppo | 0.401 | 20.8 | 9.51 | 9384 |

These match member 4's own aggregate table, which is independent evidence that the new script measures
the same quantities: member 4 pooled nine PPO episodes (three models x three seeds) and reports 20.9
stopped vehicles, while `evaluate_all.py` uses one model over three seeds and reports 20.8. That 0.1
difference is the pooling, not a disagreement.

## What was NOT executed here, and why

* **PPO training from scratch.** Training a 300k-step model takes 8-23 minutes per run on the team's
  machine; the seven committed models, their progress CSVs and their training times were verified for
  internal consistency instead of being retrained. They are presented as the team's runs.
* **A live SUMO GUI.** The container has no display. The demo replays recorded episodes, which is why it
  runs anywhere.
* **Any change to GitHub.** Nothing was pushed. The delivery is a copy to upload yourself.
