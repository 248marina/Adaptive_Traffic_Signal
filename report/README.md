<p align="center"><img src="../assets/header_report.gif" width="800"></p>

<h1 align="center">Report</h1>

<p align="center">The written report: eleven A4 pages as a PDF and an editable DOCX, with the figures it cites.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Holds the report and the figures it embeds. Every number in the text comes from `results/comparison_summary.csv` or from a file that `comparison_analysis/verify_outputs.py` re-derives, so the document cannot drift from the data without the verification step failing.

**What it does not do.** It does not compute anything. The figures are copies of files produced by the analysis folders, and the numbers are transcribed from the result tables.

## Files, in run order

| File | Purpose |
|---|---|
| `Adaptive_Traffic_Signal_Report.pdf` | the report, eleven A4 pages, for reading and submission |
| `Adaptive_Traffic_Signal_Report.docx` | the same report, editable |
| `figures/fig_results.png` | the four-controller comparison on the training demand |
| `figures/fig_vs_cyclic.png` | the comparison against the hand-written cyclic plans |
| `figures/gui_grid.png` | the 4x4 grid in the SUMO GUI |
| `figures/gui_closeup.png` | one junction, close up |

## Quick start

Nothing to install; open the PDF. To rebuild the figures the report uses:

```bash
python -m comparison_analysis.make_plots
python -m qlearning_agent.plot_results
python -m ppo_agent.plot_learning
```

Each command rewrites its figures and exits quietly; `plot_results` prints `plots created`.

## Outputs

The PDF and the DOCX above. The DOCX is the editable version of the same text, so a change made in Word has to be carried back to the PDF by hand.

<p align="center"><img src="figures/fig_results.png" width="70%"></p>

<p align="center"><img src="figures/fig_vs_cyclic.png" width="70%"></p>

## Key findings

- The report carries the ten-seed numbers: 6.895 s for fixed-time against 0.410 s for PPO, and the 10 s and 5 s contrasts stated with their p-values.
- The limitations section is part of the report, not an appendix: waiting time is a stop time, ten seeds establish only large differences, SHAP is post-hoc.

## Gotchas

- The report and the slides quote the same numbers. Change one and the other is stale.
- Regenerating figures does not rebuild the PDF; the figures have to be re-embedded in the DOCX and exported again.
- `figures/` holds copies. The originals live in `comparison_analysis/outputs/`, `qlearning_agent/outputs/` and `ppo_agent/outputs/`.

---

**Previous in the pipeline:** [comparison_analysis](../comparison_analysis/README.md), [qlearning_agent](../qlearning_agent/README.md) and [ppo_agent](../ppo_agent/README.md). **Next:** [slides](../slides/README.md). Back to the [main README](../README.md).
