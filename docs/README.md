<p align="center"><img src="../assets/header_docs.gif" width="800"></p>

<h1 align="center">Docs</h1>

<p align="center">The data dictionary and the requirements matrix: what every column means, and which file satisfies which requirement.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Two reference documents. `DATA_DICTIONARY.md` describes every column of every result file, so a reader can tell what a number measures without reading the code. `REQUIREMENTS_MATRIX.md` maps each requirement of the course brief to the file that implements it and the evidence that it works.

**What it does not do.** It does not run anything and it does not hold results. It describes files that live elsewhere in the repository.

## Files, in run order

| File | Purpose |
|---|---|
| `DATA_DICTIONARY.md` | column by column: result CSVs, decision logs, significance and convergence tables |
| `REQUIREMENTS_MATRIX.md` | requirement, the file that implements it, the evidence it works |

## Quick start

Read them. Both are plain Markdown and render on GitHub. To check the requirements matrix is still true, run the verification the repository ships:

```bash
python comparison_analysis/verify_outputs.py
```

It ends with `ALL CHECKS PASSED` when every number the documents quote still recomputes.

## Outputs

No generated files.

<p align="center"><img src="../assets/header_docs.gif" width="70%"></p>

## Key findings

- The dictionary is the fastest way to answer "what does `mean_waiting` actually measure": it is a stop time per vehicle, not a trip delay.
- The matrix is the file to open when a requirement has to be pointed at.

## Gotchas

- The dictionary describes the files as they are now; if a column is added, update it in the same commit.
- Paths inside both documents are relative to the repository root.

---

**Previous in the pipeline:** [results](../results/README.md) and [comparison_analysis](../comparison_analysis/README.md) produce the files it describes. Back to the [main README](../README.md).
