# Documentation

| File | What it is |
|---|---|
| `DATA_DICTIONARY.md` | Every result file in the repository, column by column: what each column means, which script writes it, and how it is regenerated. |
| `REQUIREMENTS_MATRIX.md` | Every requirement from the project plan, the file that satisfies it, and the evidence that it was run. |

## Where the numbers come from

`DATA_DICTIONARY.md` is the map from a number in the report or on the dashboard back to the file that
holds it. The four result folders it describes are:

| Folder | Produced by |
|---|---|
| `qlearning_agent/outputs/` | `qlearning_agent/train_qlearning.py`, `evaluate.py`, `explain_xai.py`, `plot_results.py` |
| `ppo_agent/outputs/` | `ppo_agent/train_ppo.py`, `eval_ppo.py`, `plot_learning.py` |
| `comparison_analysis/outputs/` | `python comparison_analysis/build_comparison.py` |
| `explainability/results/shap/` | `python -m explainability.shap_ppo` |

`results/` holds a separate, independent run of `evaluate_all.py` and is described in
`results/README.md`.

## Checking it still holds

```bash
python comparison_analysis/verify_outputs.py
```

It re-reads the source files and fails if any table, percentage, paired test or compute-cost row does
not trace back to them. It ends with `ALL CHECKS PASSED` when everything agrees.
