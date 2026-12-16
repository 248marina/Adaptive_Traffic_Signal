<div align="center">

# Adaptive Traffic Signal Control with Reinforcement Learning

**A 4×4 urban grid in SUMO, 16 signalised junctions, controlled by tabular Q-learning and a
shared-policy PPO agent, explained with XAI and SHAP, and compared against the fixed-time program and
hand-written cyclic plans.**

*The integrated version of a five-role course project: the two controllers, the comparison, the
explanation, a recorded viewer, a results dashboard, the report and the deck.*

</div>

---

## What this is

Traffic lights on a fixed plan keep giving green to empty roads. This project replaces the plan with a
controller that looks at the traffic it can see right now and chooses the next green phase. Sixteen
junctions are controlled at the same time, so the problem is multi-agent: one agent per junction, one
shared network, one shared demand.

Four things are compared on exactly the same simulation settings:

| Controller | What it is |
|---|---|
| **Fixed-time** | SUMO's own static program, the baseline every real junction runs |
| **Cyclic 5 / 10 / 15 / 30 s** | Hand-written round-robin plans that switch every N seconds. The 10 s plan is the strongest non-learning baseline |
| **Q-learning** | One tabular Q-table per junction, epsilon-greedy, fine state encoding, plus surrogate explanations |
| **PPO** | One neural policy shared by all 16 junctions (stable-baselines3), explained with SHAP |

A seeded random controller is included as a floor.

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

Means ± standard deviation over the evaluation seeds. PPO pools three trained models, 30 runs.
Paired t-tests on the same seeds, training demand:

- Against the **10 s cycle**, PPO cuts waiting time by **5.0 %** (p = 0.021), queue length by **39 %**
  (p = 3 × 10⁻¹⁰) and raises speed by **24 %**; throughput rises 0.56 % (p = 2.5 × 10⁻⁸).
- One honest wrinkle: the **5 s** cycle is marginally better on waiting time than the 10 s one
  (0.429 s against 0.432 s), so against the 5 s plan PPO's waiting-time edge is 4.3 % at p = 0.051 and
  is **not** established at 5 %. Its queue-length (39 % lower, p = 5 × 10⁻¹⁰) and throughput
  (0.53 % higher, p = 5 × 10⁻¹⁰) advantages are.
- PPO beats Q-learning on every metric: waiting −20.8 % (p = 4 × 10⁻⁷), queue −34.5 % (p = 7 × 10⁻⁹).
- Q-learning is **worse** than the 10 s cycle on waiting time (+19.8 %, p = 3 × 10⁻⁷) while it is
  better on queue length (−7.1 %, p = 0.001) and speed (+9.8 %).

Read it honestly:

- Both learned controllers beat fixed-time by a wide margin, but so does a hand-written cyclic plan.
  The comparison that carries information is against the **10 s cycle**, not against fixed-time.
- Waiting time saturates near zero on this grid once the network is not congested, so it stops
  separating the methods; queue length, speed and throughput separate them better.
- The ranking depends on the traffic level. At x1.2 the short cycles and Q-learning post low waiting
  times only because they leave 1,200–1,340 vehicles outside the network; PPO 600k single-demand leaves
  3 there and keeps the queue at 55 against 120 for the 10 s cycle. `comparison_analysis/REPORT.md`
  §4.7 has the whole table.

Every table, per-seed row, interval and caveat is in `comparison_analysis/REPORT.md` and
`comparison_analysis/outputs/`, and on the dashboard's Comparison, Significance and Data pages.

## Look at it first: the recorded viewer (nothing to install)

`demo/` is a self-contained page that replays recorded episodes of the three controllers. No Python,
no SUMO, no internet.

1. Unzip the repository anywhere.
2. Open `demo/index.html` in Chrome, Edge, Firefox or Safari (double-click it, or drag it into a
   browser window).
3. You should see a dark page titled *Adaptive Traffic Signal Control*: a flat schematic of 16
   junctions, cars moving along the roads, a control bar with Pause, speed buttons, *Whole grid* /
   *Close-up* and a timeline, and a panel listing Fixed-time, Q-learning and PPO. Clicking one replays
   that controller's recorded episode. **Results** shows the measured table, **How it works** the
   method, and **3D view** opens the perspective view of the same episode.

Keep the rest of `demo/` beside `index.html`; the page loads its data and code from there. It is a
replay of recorded state, not a live simulation. If the browser refuses to load local files:

```bash
python -m http.server 8000 --directory demo   # then open http://localhost:8000
```

## The results dashboard (Python + Node, no SUMO)

`dashboard/` is a React front end with a FastAPI back end over the result files this repository
commits. It answers the questions a reader of the comparison report actually has: which controller
wins on each demand pattern, by how much, whether the difference survives a paired test, how the
policies learned, what the explainability analysis found, and which files every number came from.

It reads the CSVs, JSON and text files in `qlearning_agent/outputs/`, `ppo_agent/outputs/`,
`comparison_analysis/outputs/` and `explainability/results/shap/` on every request. It holds no second
copy of any number, runs no simulation and trains nothing.

Two terminals, from the repository root. The API on port 8000:

```powershell
cd dashboard\backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The interface on port 5173:

```powershell
cd dashboard\frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Check the API with <http://127.0.0.1:8000/api/health>, which returns the
repository root it resolved. To run everything from one server, `npm run build` in `dashboard/frontend`
and then start the backend alone: it serves the built interface at <http://127.0.0.1:8000>.

The folder names it reads are resolved in one place, `dashboard/backend/app/config.py`, and the
dashboard falls back to the per-member folder names if only those are present.
[`dashboard/README.md`](dashboard/README.md) lists every page and every endpoint.

## Run the experiments

Python 3.10 or 3.11 and about 2 GB of disk for the RL libraries. SUMO comes from pip, there is nothing
to install system-wide.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .

python check_obs.py                # 16 agents, 11-value state, 2 green phases per junction
python run_checks.py               # every check in the repository, one PASS/FAIL table
python evaluate_all.py --libsumo   # fixed-time, cyclic-10s, Q-learning and PPO, same seeds
```

`evaluate_all.py` writes `results/comparison_long.csv`, `results/comparison_summary.csv` and a run
manifest with the model checksums. That file is the independent re-evaluation of the four methods on
seeds 100–102; the analysis tables the report and the dashboard use are built by
`comparison_analysis/build_comparison.py` from the per-package result files:

```bash
python comparison_analysis/build_comparison.py   # rebuilds comparison_analysis/outputs/
python comparison_analysis/verify_outputs.py     # re-derives every number from the source files
```

`verify_outputs.py` exits 0 with `ALL CHECKS PASSED` when the tables, the improvement percentages, the
paired tests and the compute-cost rows all trace back to the files that produced them.

To open SUMO's own GUI, `python build_env.py` steps the network with random actions for 500 steps, and
`traffic_env.make_env(use_gui=True)` does the same with a trained controller driving it.

## What is in the repository

Two layers, on purpose. The work packages are named after what they contain; the per-member folders
are the original role folders, kept as they were submitted. They hold the same work, and the result
files are identical.

```
.
├── traffic_env.py              the one environment factory: network, demand, min_green, delta_time, 3600 s
├── sumo_setup.py               sets SUMO_HOME from the pip-installed SUMO package
├── build_env.py                builds the environment and steps it 500 times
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
├── docs/                       the data dictionary and the requirements matrix
│
├── member2/                    Q-learning (role 2), original folder
├── member3/                    PPO (role 3), original folder
├── member4/                    evaluation and comparison (role 4), original folder
└── member5/                    SHAP explainability (role 5), original folder
```

Every folder has its own README with the commands for that part. `docs/DATA_DICTIONARY.md` describes
every result file column by column.

## The report and the deck

| File | What it is |
|---|---|
| `report/Adaptive_Traffic_Signal_Report.pdf` | the report, eleven A4 pages |
| `report/Adaptive_Traffic_Signal_Report.docx` | the same report, editable |
| `slides/Adaptive_Traffic_Signal_Presentation.pptx` | the deck, 15 slides, editable |
| `slides/Adaptive_Traffic_Signal_Presentation.pdf` | the deck as PDF |

**A note on the two evaluations.** The report and the deck are the submitted documents, built on the
three-seed evaluation (seeds 100–102). The result files in this repository are the later ten-seed final
evaluation, which is what the tables, the significance tests and the dashboard read. The measured
means agree to the third decimal; the one claim that moved is the waiting-time contrast against the
10 s cycle, from p = 0.19 at three seeds to p = 0.021 at ten. Where the documents and the result files
disagree on significance, the result files are the current ones, and
`comparison_analysis/REPORT.md` §4.5 is the section that says so.

## How the numbers were produced

- **Network and demand.** `4x4-Lucas`: 16 signalised junctions, 9600 vehicles released in the first
  3600 s from `4x4c1c2c1c2.rou.xml`. Generalisation runs use `4x4c1.rou.xml` (stochastic flows),
  `4x4c2.rou.xml` (same volume, different distribution) and SUMO's `--scale` at 0.8 and 1.2.
- **Episode.** 3600 s, `min_green = 5 s`, `delta_time = 5 s`: 720 decisions per junction, 11,520
  agent-steps per episode.
- **Observation and action.** Eleven numbers per junction (green-phase one-hot, min-green flag, four
  lane densities, four queue lengths) and two actions (which green phase to serve next).
- **Reward.** `diff-waiting-time`, the change in the junction's accumulated waiting time.
- **Metrics.** `mean_waiting` is a *current stop time* (`traci.vehicle.getWaitingTime`), not a trip
  delay; `mean_queue` counts halting vehicles; `mean_speed`; `throughput`; and `final_backlogged` for
  the vehicles that never entered the network. Definitions and their limits are in
  `docs/DATA_DICTIONARY.md`.
- **Statistics.** Paired t-tests over the evaluation seeds, with Cohen's dz and a 95 % interval. A
  difference is called established only when p < 0.05. Seeds are shared by every controller, so the
  same seed means the same traffic.

## What the numbers do not say

- Waiting time is a stop time, not a trip delay, so it cannot be compared with a queueing-theory
  average delay, and it is small in absolute terms on this grid.
- Ten seeds is enough to establish large differences, not small ones; the intervals are in
  `comparison_analysis/outputs/significance.csv`.
- The default fixed-time program is a weak baseline. Most of the improvement over it comes from the
  baseline, not from learning.
- Two demand files are the weakest scenarios and are flagged as such; no claim rests on them.
- The explanations are post-hoc: SHAP describes the policy, it does not prove the policy reasons the
  way a human would.

## Who wrote what

The project was split by role. `docs/REQUIREMENTS_MATRIX.md` maps every requirement to the file that
satisfies it and to the evidence it was run.

| Role | Part | Where it lives now |
|---|---|---|
| 1 | Environment and multi-agent design | `traffic_env.py`, `sumo_rl/`, `check_obs.py`, `build_env.py` |
| 2 | Q-learning and its surrogate explanations | `qlearning_agent/` (`member2/`) |
| 3 | PPO with a shared policy | `ppo_agent/` (`member3/`) |
| 4 | Evaluation, comparison and significance | `comparison_analysis/` (`member4/`), `dashboard/` |
| 5 | SHAP explanations of the PPO policy | `explainability/` (`member5/`) |
| 6 | Demo, GUI and the report | `demo/`, `report/`, `slides/` |

`sumo_rl/` is the upstream `LucasAlegre/sumo-rl` package, not our code; one line in
`sumo_rl/environment/env.py::encode()` is changed so the Q-table key is hashable. Everything else is
ours.

## Licence and credit

Code under the repository's `LICENSE`. `sumo_rl/` keeps its own upstream licence and citation; see
`CITATION.bib`. The networks under `sumo_rl/nets/` come from `sumo-rl` and their original sources.
