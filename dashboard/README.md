<p align="center"><img src="../assets/header_dashboard.gif" width="800"></p>

<h1 align="center">Results Dashboard</h1>

<p align="center">A React front end over a FastAPI back end that reads the committed result files on every request, so the numbers on screen are the numbers in the repository.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Serves the study as a browsable site: six pages over the same result files the report uses. The back end reads the CSVs and JSON on each request, so re-running an analysis changes the dashboard with no code change. The front end is React with Vite and Tailwind.

**What it does not do.** It does not run SUMO and does not train anything. It cannot show a number that is not in the committed result files.

## Files, in run order

| File | Purpose |
|---|---|
| `backend/requirements.txt` | fastapi and uvicorn, nothing else |
| `backend/app/config.py` | where the result files live; `DASHBOARD_REPO_ROOT` overrides it |
| `backend/app/store.py` | CSV, JSON and text reads with an mtime cache |
| `backend/app/data.py` | comparison tables, runs, significance tests |
| `backend/app/overview.py` | the headline and the caveats, assembled from the data |
| `backend/app/learning.py` | convergence, learning curves, compute cost |
| `backend/app/xai.py` | SHAP importance and distributions, Q-table surrogates |
| `backend/app/provenance.py` | file inventory, consistency checks, git commit |
| `backend/app/main.py` | the FastAPI app and the SPA fallback |
| `frontend/src/pages/` | one file per page |
| `frontend/src/components/charts.tsx` | bar chart, learning curves, forest plot, distributions |
| `frontend/src/lib/api.ts` | typed API client |

## Quick start

**Windows PowerShell**, two terminals:

```powershell
cd dashboard\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
cd dashboard\frontend
npm install
npm run dev
```

**Linux / macOS**, two terminals:

```bash
cd dashboard/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

```bash
cd dashboard/frontend
npm install
npm run dev
```

Open <http://localhost:5173>. One server instead of two:

```bash
cd dashboard/frontend && npm run build
cd ../backend && python -m uvicorn app.main:app --port 8000   # then open http://localhost:8000
```

> [!NOTE]
> On Windows, if Application Control or a Group Policy blocks `.venv\Scripts\pip.exe` (`Program 'pip.exe' failed to run ... An Application Control policy has blocked this file`), use `python -m pip` instead: `python -m pip install -r requirements.txt`. Use `python -m pip` for every pip command, and `python -m <module>` for any other blocked console script in `.venv\Scripts`. It is a policy on the machine, not a problem in this repository.

## Outputs

No files are written; the dashboard reads. Endpoints:

| Endpoint | What it returns |
|---|---|
| `/api/health` | status and the repository root it resolved |
| `/api/meta` | seeds, model count, run count, method labels |
| `/api/overview` | the headline, the caveats and the best-controller cards |
| `/api/comparison` | per-method and per-variant tables |
| `/api/runs` | every evaluation run, one row each |
| `/api/significance` | paired tests with Cohen's dz and the 95 % interval |
| `/api/learning` | convergence, learning curves, compute cost |
| `/api/cost` | training and evaluation time per model |
| `/api/xai` | SHAP importance and distributions, Q-table surrogates |
| `/api/provenance` | file inventory, consistency checks, the git commit |

Pages: Overview, Comparison, Significance, Learning, Explainability, Data.

<!-- screenshot placeholders, one per page: dashboard/docs/overview.png, comparison.png, significance.png, learning.png, explainability.png, data.png -->

## Key findings

- The Overview page states the result and the caveat together: PPO is 94.1 % below the fixed-time program on waiting time, and its 4.3 % waiting-time edge over the 5 s plan is not established (p = 0.051).
- Every page names the seeds and the file it read, so a screenshot can be traced back to a CSV.

## Gotchas

- Ports: 8000 for the API, 5173 for the Vite dev server. If one is taken, change both the uvicorn port and `VITE_API_BASE`.
- The dev server proxies `/api` to port 8000; if the API is not running, the pages show empty states rather than an error.
- If the back end cannot find the result files, set `DASHBOARD_REPO_ROOT` to the repository root.
- `npm run build` is only needed for single-server mode; the dev server does not use `dist/`.

---

**Previous in the pipeline:** [results](../results/README.md) and [comparison_analysis](../comparison_analysis/README.md) produce what it reads. Back to the [main README](../README.md).
