# Member 5: SHAP results (for the "XAI methods" section)

Setup: 4 PPO models of ppo_agent (single demand seeds 1,2; multi demand seeds 1,2), evaluation seeds 100-102,
17.6k-20.4k real decisions per model (min-green passed), KernelExplainer, background = 50 k-means centres,
400 explained decisions. Two targets: P(policy picks phase 1) and P(light switches phase).

## Findings
1. **Traffic density decides the action.** For P(phase 1), density features hold 70-84% of total |SHAP|
   (queue 6-16%, current phase 10-19%).
2. **Direction is logical.** More density on lanes served by phase 1 raises P(phase 1); more density on lanes of
   phase 0 lowers it (Spearman feature value vs SHAP = +-0.95).
3. **The policy equals the rule "green to the busier pair of lanes"** in 98.8% / 99.2% (single) and 88.5% / 95.7% (multi)
   of decisions, and in 100% when the density gap is large.
4. **The single-demand models almost always switch** (94.9% / 95.7% of real decisions), i.e. they behave like a
   short cyclic plan. This matches comparison_analysis's report, where the 10 s cyclic plan (0.43 s waiting) is close to PPO (0.40 s).
   The multi-demand models switch less (69.1% / 87.8%) and rely more on the current phase (stickier policy).
5. Queue features matter little; `queue_ph1_laneA` has a counter-intuitive sign (high queue lowers P(phase 1)),
   probably because queue and density are strongly correlated. Mention as a limitation.

## Tests (all four models)
| Test | Result |
|---|---|
| A additivity, sum(SHAP)+base = prediction | max gap 0.0000 |
| B ranking stability (other background size, held-out seed) | Spearman 0.93-1.00, top-3 overlap 2/3 to 3/3 |
| C faithfulness, shuffle top-3 vs bottom-3 features | 17x to 257x larger output change for the top-3 |
| D direction (feature value vs SHAP) | logical, see finding 2 |
| E simple rule agreement | 88.5%-99.2% (chance 50%) |
| Model copy equals ppo_agent's eval | max relative difference 1.4e-16 |

## Limits (write these in the report)
- SHAP explains the model, it does not prove the model is right.
- Features are per-junction local; the shared policy is explained on all 16 junctions together.
- Few training seeds (2 per setting); explanations from evaluation seeds 100-102 only, one demand file.
- KernelExplainer treats features as independent; density and queue are correlated.
