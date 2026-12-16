<p align="center"><img src="../assets/header_slides.gif" width="800"></p>

<h1 align="center">Presentation</h1>

<p align="center">The 15-slide deck: 16:9, dark navy with the signal colours, as PPTX and PDF.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Holds the deck used to present the study. It follows the same order as the report: question, environment, the two learned controllers, the baselines, the results, the significance, the explanations, the limits.

**What it does not do.** It does not compute numbers and it does not embed live data. Every figure on a slide is a copy of an analysis output.

## Files, in run order

| File | Purpose |
|---|---|
| `Adaptive_Traffic_Signal_Presentation.pptx` | the editable deck, 15 slides, 16:9 |
| `Adaptive_Traffic_Signal_Presentation.pdf` | the same deck exported for sharing |

## Quick start

Open the PPTX in PowerPoint, Keynote or LibreOffice. To regenerate the PDF from the PPTX:

```bash
libreoffice --headless --convert-to pdf slides/Adaptive_Traffic_Signal_Presentation.pptx
```

It writes the PDF next to the PPTX.

## Outputs

The two files above, both committed.

<p align="center"><img src="../assets/header_slides.gif" width="70%"></p>

## Key findings

- The deck states the headline the same way the report does: 6.895 s to 0.410 s against the SUMO default, 5.0 % on waiting time against the 10 s plan at p = 0.021, and the 5 s caveat on the same slide as the claim.
- The limits slide is part of the deck, not an afterthought.

## Gotchas

- The PDF is an export, not a source. Edit the PPTX, then export again.
- LibreOffice renders fonts slightly differently from PowerPoint; check the PDF after converting.
- The deck and the report must not disagree. The numbers on both come from `results/comparison_summary.csv`.

---

**Previous in the pipeline:** [report](../report/README.md). Back to the [main README](../README.md).
