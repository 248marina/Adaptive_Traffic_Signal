<div align="center">

# Adaptive Traffic Signal Control with Reinforcement Learning

**A 4×4 SUMO grid, 16 signalised junctions, controlled by tabular Q-learning and a shared-policy PPO
agent, explained with XAI and SHAP, and compared against SUMO's fixed-time program and hand-written
cyclic plans.**

*A five-role course project: the two controllers, the comparison, the explanations, a recorded viewer,
a results dashboard, the report and the deck.*

</div>

---

## What you need

| To look at | What to install |
|---|---|
| The recorded viewer (`demo/`) | Nothing. A browser. |
| The results dashboard (`dashboard/`) | Python 3.11 and Node 18+ |
| The experiments and the checks | Python 3.11, about 2 GB of disk |

SUMO is not a separate install: it comes from pip (`eclipse-sumo`, `libsumo`, `sumolib`, `traci`, all
pinned to 1.29.0). Python **3.11** matters: `requirements.txt` pins the versions the experiments were
run with, and those pins do not resolve on 3.10.

---

## 1. Look at the viewer (30 seconds, nothing to install)

Unzip or clone the repository, then open **`demo/index.html`** in Chrome, Edge, Firefox or Safari
(double-click it, or drag it into a browser window).

You should see a dark page titled *Adaptive Traffic Signal Control*: a schematic of 16 junctions with
cars moving, a control bar with Pause, speed buttons, *Whole grid* / *Close-up* and a timeline, and a
panel listing Fixed-time, Q-learning and PPO. Clicking one replays that controller's recorded episode.
**Results** shows the measured table, **How it works** the method, and **3D view** opens a perspective
view of the same episode.

Keep the rest of `demo/` beside `index.html`; the page reads its data and code from there. It is a
replay of recorded state, not a live simulation. If the browser refuses to load local files:

```bash
python -m http.server 8000 --directory demo   # then open http://localhost:8000
```

## 2. Look at the dashboard (Python + Node, no SUMO)

Two terminals, from the repository root. The API on port 8000:

```bash
cd dashboard/backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The interface on port 5173:

```bash
cd dashboard/frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The dev server proxies `/api` to `127.0.0.1:8000`, so both halves work
with no configuration. Six pages: Overview, Comparison, Significance, Learning and cost,
Explainability, Data and sources.

To run everything from one server instead, build the interface once and start only the API:

```bash
cd dashboard/frontend && npm run build
cd ../backend && python -m uvicorn app.main:app --port 8000   # then open http://localhost:8000
```

Check the API directly at <http://127.0.0.1:8000/api/health>: it returns the repository root it
resolved. The other endpoints are `/api/meta`, `/api/overview`, `/api/comparison`,
`/api/runs`, `/api/significance`, `/api/learning`, `/api/cost`, `/api/xai` and `/api/provenance`.
`dashboard/README.md` describes each page and endpoint.

The dashboard reads the result files in `qlearning_agent/outputs/`, `ppo_agent/outputs/`,
`comparison_analysis/outputs/` and `explainability/results/shap/` on every request. It holds no copy of
any number, runs no simulation and trains nothing, so a rerun shows up on refresh. The folder names are
resolved in one place, `dashboard/backend/app/config.py`.

## 3. The report and the deck

| File | What it is |
|---|---|
| `report/Adaptive_Traffic_Signal_Report.pdf` | the report, eleven A4 pages |
| `report/Adaptive_Traffic_Signal_Report.docx` | the same report, editable |
| `slides/Adaptive_Traffic_Signal_Presentation.pptx` | the deck, 15 slides, editable |
| `slides/Adaptive_Traffic_Signal_Presentation.pdf` | the deck as PDF |

Both documents are built on the same ten-seed evaluation as the tables and the dashboard, so the
numbers agree across all of them.

## 4. Run the experiments and the checks

From the repository root, with Python 3.11:

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .                     # installs the sumo_rl package in this repository
```

Then, in this order:

```bash
python check_obs.py                  # the simulator starts: 16 agents, 11-value state, 2 green phases
python run_checks.py                 # every check in the repository, one PASS/FAIL table
python evaluate_all.py --libsumo     # fixed-time, cyclic-10s, Q-learning and PPO, same seeds
```

What each one prints, as measured on a clean checkout:

- `check_obs.py`: `size of state: 11`, `number of green phases: 2`, `number of lanes: 4`, then the
  state vector. TraCI prints `Retrying in 1 seconds` lines while the connection opens; they are noise.
- `run_checks.py`: a table that ends `13/13 checks passed`.
- `evaluate_all.py --libsumo`: one line per method and seed (twelve lines), then
  `written to results`. The summary it writes gives fixed-time 6.895 s of waiting and 124.3 stopped
  vehicles, cyclic-10s 0.432 / 35.1, Q-learning 0.518 / 32.6 and PPO 0.410 / 21.4. It writes
  `results/comparison_long.csv`, `results/comparison_summary.csv` and `results/run_manifest.json`;
  the twelve episodes take about 40 seconds.

The analysis tables the report and the dashboard read are rebuilt from the per-package result files,
not by `evaluate_all.py`:

```bash
python comparison_analysis/build_comparison.py   # rebuilds comparison_analysis/outputs/
python comparison_analysis/verify_outputs.py     # re-derives every number; ends ALL CHECKS PASSED
```

Individual parts have their own entry points, listed in each folder's README: Q-learning training and
its five test gates (`qlearning_agent/`), PPO training and learning curves (`ppo_agent/`), the
significance tests and figures (`comparison_analysis/`), the SHAP analysis and the policy check
(`explainability/`), and the viewer data (`demo/`).

To open SUMO's own GUI (needs a display): `python build_env.py` steps the network with random actions
for 500 steps, and `traffic_env.make_env(use_gui=True)` does the same with a trained controller.

## The numbers

Same network (`sumo_rl/nets/4x4-Lucas/4x4.net.xml`), same demand file (`4x4c1c2c1c2.rou.xml`, 9,600
vehicles released in the first 3,600 s), 3,600 s episodes, `min_green = 5 s`, `delta_time = 5 s`. Ten
evaluation seeds (100–109) on the training demand, five at the other traffic levels and three on the
other demand files: 346 runs in total.

| Controller | Waiting time (s) ↓ | Stopped vehicles ↓ | Speed (m/s) ↑ | Throughput (veh) ↑ |
|---|---|---|---|---|
| Fixed-time (SUMO default) | 6.895 ± 0.014 | 124.3 ± 0.3 | 6.23 | 9,292 |
| Cyclic 10 s | 0.432 ± 0.011 | 35.1 ± 0.8 | 7.63 | 9,332 |
| Q-learning | 0.518 ± 0.015 | 32.6 ± 1.3 | 8.38 | 9,359 |
| **PPO, shared policy (300k)** | **0.410 ± 0.026** | **21.4 ± 1.4** | **9.45** | **9,384** |

Means ± standard deviation over the evaluation seeds; PPO pools three trained models, 30 runs. Paired
t-tests on the same seeds, training demand:

- Against the **10 s cycle**, PPO cuts waiting time by **5.0 %** (p = 0.021), queue length by **39 %**
  (p = 3 × 10⁻¹⁰) and raises speed by **24 %**; throughput rises 0.56 % (p = 2.5 × 10⁻⁸).
- The **5 s** cycle is marginally better on waiting time than the 10 s one (0.429 s against 0.432 s),
  and against it PPO's waiting-time edge is 4.3 % at p = 0.051, **not** established at 5 %. Its
  queue-length (39 % lower, p = 5 × 10⁻¹⁰) and throughput (0.53 % higher, p = 5 × 10⁻¹⁰) advantages are.
- PPO beats Q-learning on every metric: waiting −20.8 % (p = 4 × 10⁻⁷), queue −34.5 % (p = 7 × 10⁻⁹).
- Q-learning is **worse** than the 10 s cycle on waiting time (+19.8 %, p = 3 × 10⁻⁷) and better on
  queue length (−7.1 %, p = 0.001) and speed (+9.8 %).

Read it honestly:

- Both learned controllers beat fixed-time by a wide margin, but so does a hand-written cyclic plan.
  The comparison that carries information is against the **10 s cycle**.
- Waiting time saturates near zero once the grid is not congested, so it stops separating the methods;
  queue length, speed and throughput separate them better.
- The ranking depends on the traffic level. At x1.2 the short cycles and Q-learning post low waiting
  times only because they leave 1,200–1,340 vehicles outside the network; PPO 600k single-demand
  leaves 3 there and keeps the queue at 55 against 120 for the 10 s cycle.

Full tables, per-seed rows, intervals and caveats: `comparison_analysis/REPORT.md` and
`comparison_analysis/outputs/`.

## What is in the repository

The folders are named after what they contain, not after who wrote them.

```
.
├── traffic_env.py              the one environment factory: network, demand, min_green, delta_time, 3600 s
├── sumo_setup.py               sets SUMO_HOME from the pip-installed SUMO package
├── build_env.py                builds the environment and steps it 500 times (SUMO GUI)
├── check_obs.py                prints the observation layout of one junction
├── evaluate_all.py             one evaluation script: every method, same seeds, one comparison CSV
├── run_checks.py               one command that runs every check in the repository
├── sumo_rl/                    the sumo-rl environment library and the networks in sumo_rl/nets/
│
├── qlearning_agent/            Q-learning: training, tuning, baselines, XAI surrogates, plots
├── ppo_agent/                  PPO: training, evaluation, learning curves, bounded tuning
├── comparison_analysis/        comparison tables, data checks, significance, figures, report section
├── explainability/             SHAP explanations of the PPO policy
│
├── demo/                       recorded viewer: 2D schematic, separate 3D city view, results tab
├── dashboard/                  results dashboard: React front end + FastAPI back end over the CSVs
├── results/                    the evaluate_all.py re-evaluation and its run manifest
├── report/                     the report (PDF + editable DOCX) and its figures
├── slides/                     the presentation (PPTX + PDF)
└── docs/                       the data dictionary and the requirements matrix
```

Every folder has its own README with what it holds and how to use it. `results/` is the independent
`evaluate_all.py` run on seeds 100–102; the tables the report and the dashboard use are the ten-seed
analysis in `comparison_analysis/outputs/`.

## How the numbers were produced

- **Network and demand.** `4x4-Lucas`: 16 signalised junctions, 9,600 vehicles released in the first
  3,600 s from `4x4c1c2c1c2.rou.xml`. Generalisation runs use `4x4c1.rou.xml` (stochastic flows),
  `4x4c2.rou.xml` (same volume, different distribution) and SUMO's `--scale` at 0.8 and 1.2.
- **Episode.** 3,600 s, `min_green = 5 s`, `delta_time = 5 s`: 720 decisions per junction, 11,520
  agent-steps per episode.
- **Observation and action.** Eleven numbers per junction (green-phase one-hot, min-green flag, four
  lane densities, four queue lengths) and two actions (which green phase to serve next).
- **Reward.** `diff-waiting-time`, the change in the junction's accumulated waiting time.
- **Metrics.** `mean_waiting` is a *current stop time* (`traci.vehicle.getWaitingTime`), not a trip
  delay; `mean_queue` counts halting vehicles; `mean_speed`; `throughput`; and `final_backlogged` for
  vehicles that never entered the network. Definitions and their limits are in `docs/DATA_DICTIONARY.md`.
- **Statistics.** Paired t-tests over the evaluation seeds, with Cohen's dz and a 95 % interval. A
  difference is called established only when p < 0.05. Every controller shares the seeds, so the same
  seed means the same traffic.

## What the numbers do not say

- Waiting time is a stop time, not a trip delay, so it cannot be compared with a queueing-theory
  average delay, and it is small in absolute terms on this grid.
- Ten seeds settle differences of a few percent, not small ones; the intervals are in
  `comparison_analysis/outputs/significance.csv`.
- The default fixed-time program is a weak baseline: most of the improvement over it comes from the
  baseline, not from learning.
- Two demand files are the weakest scenarios and are flagged as such; no claim rests on them.
- The explanations are post-hoc: SHAP describes the policy, it does not prove the policy reasons the
  way a human would.

## If something does not work

- **`pip install -r requirements.txt` fails with "No matching distribution"**: you are on Python
  3.10 or older. The pins target 3.11.
- **The dashboard says "Could not reach the results API"**: the backend is not running, or not on
  port 8000. The dev server proxies to `127.0.0.1:8000`; if you move the API, change the target in
  `dashboard/frontend/vite.config.ts` or set `DASHBOARD_REPO_ROOT` / the proxy as that file explains.
- **Port 8000 or 5173 is busy**: `--port 8001` for uvicorn, `npm run dev -- --port 5174` for Vite.
- **TraCI prints `Retrying in 1 seconds`**: normal while the connection opens; the run continues.
- **The 3D view is blank**: the browser has no WebGL; the page falls back to a captured frame.
- **A number looks stale**: the dashboard caches by file modification time, so a refresh is enough;
  no restart needed.

## Who wrote what

| Role | Part | Where it lives |
|---|---|---|
| 1 | Environment and multi-agent design | `traffic_env.py`, `sumo_rl/`, `check_obs.py`, `build_env.py` |
| 2 | Q-learning and its surrogate explanations | `qlearning_agent/` |
| 3 | PPO with a shared policy | `ppo_agent/` |
| 4 | Evaluation, comparison and significance | `comparison_analysis/`, `dashboard/` |
| 5 | SHAP explanations of the PPO policy | `explainability/` |
| 6 | Demo, GUI and the report | `demo/`, `report/`, `slides/` |

`sumo_rl/` is the upstream `LucasAlegre/sumo-rl` package, not our code; one line in
`sumo_rl/environment/env.py::encode()` is changed so the Q-table key is hashable. Everything else is
ours. Code under the repository's `LICENSE`; the networks under `sumo_rl/nets/` keep their original
sources and citations.
