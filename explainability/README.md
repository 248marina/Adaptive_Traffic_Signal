# Member 5: SHAP explanations of the PPO policy

Run from the repo root (needs SUMO + `pip install shap scipy`; PyTorch is NOT needed):

```
python -m explainability.validate_policy --model ppo_agent/models/ppo_4x4_300000_s1.zip --expected ppo_agent/outputs/eval_ppo_4x4_300000_s1.csv
python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --tag single_s1
python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_300000_s2.zip --tag single_s2
python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_600000_s1_multi.zip --tag multi_s1
python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_600000_s2_multi.zip --tag multi_s2
python -m explainability.compare_models
```

| File | Purpose |
|---|---|
| `np_policy.py` | Loads a Stable-Baselines3 PPO `.zip` and runs its policy in pure numpy. |
| `validate_policy.py` | Test: reproduces ppo_agent's published evaluation (max relative difference 1e-16). |
| `shap_ppo.py` | Logs the agent's decisions in SUMO, runs SHAP (KernelExplainer), plots, runs tests A-E. |
| `compare_models.py` | Table + figure comparing the four models. |

Outputs are in `explainability/results/shap/<tag>/` (plots, CSVs, `tests.txt`), which is where the
committed results already are.

Feature names: in all 16 junctions green phase 0 serves lanes 0,1 and green phase 1 serves lanes 2,3
(checked on the real environment), so `ph0_laneA/B` = lanes of phase 0, `ph1_laneA/B` = lanes of phase 1.

Only decisions with `min_green_passed = 1` are explained: otherwise sumo-rl ignores the agent's action.
