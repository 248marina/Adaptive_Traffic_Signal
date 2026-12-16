# Report

| File | What it is |
|---|---|
| `Adaptive_Traffic_Signal_Report.pdf` | The final report, eleven A4 pages, ready to submit or print |
| `Adaptive_Traffic_Signal_Report.docx` | The same report, editable |
| `figures/` | The figures used in the report |

Both files are in this folder, so the report travels with the repository.

Every body page carries a thin header band (isometric motif plus a signal-cycle accent) and a matching
footer band with the page number; the cover is its own section, full-bleed, with no bands. Nothing is printed
behind body text.

The report follows the project plan: introduction and motivation, objectives, the RL and multi-agent
design, the environment, the two techniques, the baselines, the evaluation protocol, the results with
their variability, the XAI and SHAP explanations, the demo, the limitations, and the role split.

The report is built on the ten-seed evaluation: every number in it comes from
`comparison_analysis/outputs/` and from the per-package result files in `qlearning_agent/outputs/`,
`ppo_agent/outputs/` and `explainability/results/shap/`, which `comparison_analysis/verify_outputs.py`
re-derives from source. `results/comparison_summary.csv` is the separate `evaluate_all.py` run on seeds
100-102 and is quoted only where the report says so.

`figures/fig_results.png` and `figures/fig_vs_cyclic.png` are generated from the ten-seed tables; the two
viewer screenshots are captured from `demo/`.

To rebuild the report figures:

```bash
python -m comparison_analysis.make_plots
python -m qlearning_agent.plot_results
python -m ppo_agent.plot_learning
```
