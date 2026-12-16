# Results dashboard

A React + FastAPI dashboard over the study's result files. It sits beside `demo/`: `demo/` shows one
recorded episode, this shows the measured results. It answers the questions a reader of
`comparison_analysis/REPORT.md` actually has: which controller wins, by how much, whether the
difference survives a significance test, how the policies learned, and what the explainability
analysis found.

It reads the committed CSVs, JSON and text files in `qlearning_agent/`, `ppo_agent/`,
`comparison_analysis/` and `explainability/` on every request. It does not run SUMO, it does not train anything, and it does not
hold a second copy of any number. Rerun an experiment, rebuild the tables, refresh the page, and
the dashboard shows the new numbers.

---

## Run it on Windows

Two processes: the API on port 8000, the interface on port 5173.

**Terminal 1, the backend**

```powershell
cd dashboard\backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

`py -3.10` or any newer interpreter works. SUMO is **not** needed: the backend only reads files.
Check it started by opening <http://127.0.0.1:8000/api/health>, which returns
`{"status":"ok","repo_root":"..."}`.

**Terminal 2, the frontend**

```powershell
cd dashboard\frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The dev server proxies `/api` to `127.0.0.1:8000`, so both halves
work with no configuration.

**Single server (optional, for a demo or a screenshot session)**

```powershell
cd dashboard\frontend
npm run build
cd ..\backend
python -m uvicorn app.main:app --port 8000
```

Then open <http://127.0.0.1:8000>. The backend serves the built interface from
`frontend/dist` when that folder exists, with a client-side route fallback.

---

## What is on each page

| Page | URL | What it shows |
|---|---|---|
| Overview | `/` | The question, the headline with its verdict, four comparison cards, the environment settings, and four limits on reading the numbers. |
| Comparison | `/comparison` | Every method on every demand pattern: bars with run-to-run standard deviation, the full table with change against fixed-time and against the best cycle, and every individual run. |
| Significance | `/significance` | Paired t-tests as a forest plot with the 95% interval drawn, then every test in a table with p, Cohen's dz and the interval. Green means the interval excludes zero. The demand-pattern filter starts on the training demand, and the table names the demand pattern in its own column, because the same contrast exists at x0.8, x1.2 and the other demand files. |
| Learning and cost | `/learning` | Steps to 90% of each run's own improvement, PPO learning curves from the training logs, the Q-learning episode curve with epsilon, and the compute-cost table. |
| Explainability | `/explainability` | SHAP importance and value spread per model and target, the share of the decision carried by density, queue and phase across all four models, the faithfulness and stability tests, and the Q-table surrogate fidelity per junction. |
| Data and sources | `/data` | The audit trail: the project's own consistency checks, every file the dashboard reads with row counts and timestamps, and the generated report tables. |

`/comparison?scenario=c2` opens a specific demand pattern directly, which is handy in a
presentation.

---

## Layout

```
dashboard/
  README.md
  backend/
    requirements.txt          fastapi, uvicorn. Nothing else.
    app/
      config.py               where the result files live
      store.py                CSV/JSON/text reads with an mtime cache
      naming.py               method labels, metric definitions, scenario notes
      data.py                 the comparison tables, the runs, the significance tests
      overview.py             the headline and the caveats, assembled from the data
      learning.py             convergence, learning curves, compute cost
      xai.py                  SHAP importance and distributions, Q-table surrogates
      provenance.py           file inventory, consistency checks, git commit
      main.py                 the FastAPI app
  frontend/
    index.html
    vite.config.ts            dev server with the /api proxy
    tailwind.config.js
    src/
      App.tsx                 routes
      components/Layout.tsx   sidebar, page header
      components/ui.tsx       panels, badges, tables, method colours
      components/charts.tsx   bar chart, learning curves, forest plot, distributions
      pages/                  one file per page
      lib/api.ts              typed API client
```

---

## The API

| Endpoint | Returns |
|---|---|
| `GET /api/health` | service status and the repository root it resolved |
| `GET /api/meta` | scenarios, methods, metric definitions, data freshness, git commit |
| `GET /api/overview` | the headline, the comparison cards, the caveats |
| `GET /api/comparison?scenario=train_demand` | per-method means, spread, runs, and the change against fixed-time and the best cycle |
| `GET /api/runs?scenario=train_demand` | one row per model and evaluation seed |
| `GET /api/significance?metric=mean_waiting` | the paired tests with intervals and a verdict |
| `GET /api/learning` | convergence, PPO progress curves, the Q-learning log, training times |
| `GET /api/cost` | the compute-cost table |
| `GET /api/xai` | SHAP importances, SHAP value distributions, tests, Q-table surrogate summary |
| `GET /api/provenance` | file inventory, consistency checks, report tables |

Interactive documentation is at <http://127.0.0.1:8000/docs>.

```powershell
curl.exe "http://127.0.0.1:8000/api/significance?metric=mean_waiting"
```

---

## How the honesty is enforced in code

Three rules, all in the backend:

1. **No number is typed into the interface.** Every figure, including the ones in sentences, is
   computed from a file at request time. The headline reads the contrast and the p-value from
   `comparison_analysis/outputs/significance.csv` and chooses its wording from whether p is below 0.05, so it
   cannot claim a win the data does not support. It reads the training-demand rows only: the same
   contrast appears again for x0.8, x1.2 and the other demand files, and those belong on the
   Significance page, not in a card that describes the training demand.
2. **Verdicts are derived, not written.** A row is "established" only when p < 0.05. Everything
   else is shown as "not established" with the interval, never as a small difference worth
   mentioning.
3. **Staleness is visible.** `/api/provenance` compares the run count in
   `comparison_long.csv` with `n_runs` in `comparison_by_method.csv`. If an experiment was rerun
   and `build_comparison.py` was not, the Data page says the tables are behind the run data
   instead of quietly showing fewer runs.

The pages carry the limits with the numbers: how many evaluation seeds stand behind each contrast (the Comparison page prints them per row), waiting time
defined as a current stop time rather than a trip delay, the default fixed-time program as a weak
baseline, the demand-dependent ranking on 4x4c2, and the fact that the
headline cards use the training demand only (other demand patterns are on the Significance page).

---

## Data it reads

| File | Used for |
|---|---|
| `comparison_analysis/outputs/comparison_by_method.csv` | the per-method table on every page |
| `comparison_analysis/outputs/comparison_long.csv` | individual runs, and the staleness check |
| `comparison_analysis/outputs/improvement.csv` | change against fixed-time and the best cyclic plan |
| `comparison_analysis/outputs/significance.csv` | every verdict on the site |
| `comparison_analysis/outputs/convergence.csv`, `compute_cost.csv` | the learning and cost page |
| `comparison_analysis/outputs/data_checks.csv`, `tables.md` | the Data page |
| `ppo_agent/outputs/progress_*.csv`, `convergence_summary.csv`, `training_time.txt` | PPO curves and training times |
| `qlearning_agent/outputs/training_log.csv` | the Q-learning training curve |
| `qlearning_agent/outputs/xai_summary.txt` | Q-table surrogate fidelity and its caveats |
| `explainability/results/shap/**` | importances, SHAP distributions, tests, cross-model comparison |

Column definitions for all of them are in `docs/DATA_DICTIONARY.md`.

---

## Changing where the files are read from

The backend resolves the repository root as three folders above `backend/app`. If you copy the
dashboard somewhere else, point it explicitly:

```powershell
$env:DASHBOARD_REPO_ROOT = "C:\path\to\Adaptive_Traffic_Signal"
python -m uvicorn app.main:app --port 8000
```

The frontend can talk to a different backend with `VITE_API_BASE`:

```powershell
$env:VITE_API_BASE = "http://127.0.0.1:9000"
npm run dev
```

---

## If something does not work

- **"Could not reach the results API"** in the browser: the backend is not running, or it is on
  another port. Start it with the command above and reload.
- **Port 8000 or 5173 already in use**: `--port 8001` for uvicorn, and `npm run dev -- --port 5174`
  for Vite. If you change the API port, update the proxy target in `vite.config.ts`.
- **A page shows n/a for every change column**: that scenario has no fixed-time or cyclic run, so
  there is nothing to compare against. The amber callout above the table says so.
- **Numbers look stale**: check the "Newest result file" tile on the Data page. The API caches by
  file modification time, so a refresh is enough; no restart needed.
