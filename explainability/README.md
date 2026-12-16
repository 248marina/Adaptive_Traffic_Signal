<p align="center"><img src="../assets/header_explainability.gif" width="800"></p>

<h1 align="center">SHAP Explainability</h1>

<p align="center">What the PPO policy looks at: SHAP values over a pure-numpy copy of the trained network, with stability and faithfulness tests on the explanations themselves.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Loads a saved PPO model, re-implements its forward pass in plain numpy so SHAP can call it cheaply, and computes KernelSHAP values for the two decisions the policy makes: whether to switch phase, and which phase to ask for. It then tests the explanations: additivity, ranking stability across backgrounds and seeds, faithfulness by shuffling features, the direction of each effect, and whether the policy follows a rule a person can state.

**What it does not do.** It does not train or change the policy, and it does not explain the Q-learning agent (that is the surrogate work in [qlearning_agent](../qlearning_agent/README.md)). SHAP values describe a fixed policy after the fact.

## Files, in run order

| File | Purpose |
|---|---|
| `np_policy.py` | the PPO policy re-implemented in numpy, so SHAP does not need PyTorch |
| `validate_policy.py` | checks the numpy copy reproduces the trained model on the same seeds |
| `shap_ppo.py` | KernelSHAP per model and tag, plus the A to E explanation tests |
| `compare_models.py` | puts the four tags side by side: importance, agreement, faithfulness ratio |
| `RESULTS.md` | the written summary of the explanations |
| `results/shap/<tag>/` | bar, beeswarm, dependence and waterfall plots, `tests.txt`, the decision log, the importance tables |

## Quick start

```bash
python -m explainability.validate_policy --model ppo_agent/models/ppo_4x4_300000_s1.zip --expected ppo_agent/outputs/eval_ppo_4x4_300000_s1.csv
python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --tag single_s1
python -m explainability.compare_models
```

`validate_policy` prints the per-seed metrics and `max relative diff: 0.0`. `shap_ppo` takes about thirty seconds and prints tests A to E. The other tags are `single_s2`, `multi_s1` and `multi_s2`.

## Outputs

`results/shap/<tag>/` holds the plots, `tests.txt`, `decisions.csv` and the importance tables. `results/shap/compare_models.png` and `compare_models.csv` put the tags side by side.

<p align="center"><img src="results/shap/single_s1/shap_beeswarm_phase1.png" width="70%"></p>

<p align="center"><img src="results/shap/single_s1/shap_bar_switch.png" width="70%"></p>

## Key findings

- The numpy copy reproduces the trained policy exactly: max relative difference 0.0 on the last run, inside the 1e-16 the check allows.
- The top features are the four lane densities (`density_ph0_laneA`, `density_ph0_laneB`, `density_ph1_laneA`, `density_ph1_laneB`) and the current-phase flags.
- Shuffling the top three features moves the output far more than shuffling the bottom three, so the ranking is faithful to the network.
- The policy agrees with a simple rule, "give green to the busier pair of lanes", in 98.8 % of decisions and in every decision where the density gap is large.
- Only decisions with `min_green_passed = 1` are explained, because those are the only ones where the agent could change the phase.

## Gotchas

- `shap` is in `requirements.txt`. Without it both scripts stop with an import error.
- SHAP runs on CPU, about thirty seconds per tag. Four tags plus `compare_models` is a couple of minutes.
- A tag is a directory under `results/shap/`; reusing one overwrites that folder.
- These are explanations of the network's response, not proof that the policy is optimal.

---

**Previous in the pipeline:** [ppo_agent](../ppo_agent/README.md). **Next:** these figures appear in [report](../report/README.md) and on the Explainability page of [dashboard](../dashboard/README.md). Back to the [main README](../README.md).
