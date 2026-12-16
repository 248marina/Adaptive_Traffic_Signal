<p align="center">
  <img src="assets/header_main.gif" alt="Adaptive Traffic Signal Control: Q-learning vs PPO on a 16-junction SUMO grid" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO" src="https://img.shields.io/badge/SUMO-1.29.0-20E49A">
  <img alt="Stable-Baselines3" src="https://img.shields.io/badge/Stable--Baselines3-PPO-F59E0B">
  <img alt="SHAP" src="https://img.shields.io/badge/XAI-SHAP-38BDF8">
  <img alt="React" src="https://img.shields.io/badge/React-dashboard-61DAFB?logo=react&logoColor=black">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-blue">
  <img alt="Verified" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center">
  <b>16 signalised junctions · one shared PPO policy · one Q-table per junction · 346 evaluation runs</b><br>
  <sub>A reinforcement-learning study of adaptive traffic lights, explained with SHAP and compared honestly against fixed-time and hand-written cyclic plans.</sub>
</p>

<p align="center">
  <a href="#results">Results</a> ·
  <a href="#see-it-first-the-recorded-viewer">Demo</a> ·
  <a href="#results-dashboard">Dashboard</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-fits-together">Architecture</a> ·
  <a href="#explore-the-repository">Folders</a> ·
  <a href="#what-the-numbers-do-not-say">Limits</a>
</p>

---

## Why this project

A fixed-time traffic light keeps giving green to empty roads. This project replaces the fixed plan with a controller that looks at the traffic it can see right now and chooses the next green phase.

Sixteen junctions are controlled at the same time, so the problem is multi-agent: one agent per junction, one shared network, one shared demand. Every controller is evaluated on exactly the same simulation settings and the same random seeds, so the comparison is fair and every number can be traced back to a file.

## The controllers

| Controller | What it is |
|---|---|
| **Fixed-time** | SUMO's own static program, the baseline every real junction runs |
| **Cyclic 5 / 10 / 15 / 30 s** | Hand-written round-robin plans that switch every N seconds. The 10 s plan is the strongest non-learning baseline |
| **Q-learning** | One tabular Q-table per junction, epsilon-greedy, fine state encoding, plus surrogate explanations |
| **PPO** | One neural policy shared by all 16 junctions (stable-baselines3), explained with SHAP |
| Random | A seeded random controller, included as a floor |

## Results

<p align="center">
  <img src="assets/results_bars.gif" alt="Animated bars: stopped vehicles and mean speed for Fixed-time, Cyclic 10 s, Q-learning and PPO" width="85%">
</p>

Same network, same demand file, 3,600 s episodes, `min_green = 5 s`, `delta_time = 5 s`. Ten evaluation seeds (100-109) on the training demand, five at the other traffic levels and three on the other demand files: **346 runs** in total. Means ± standard deviation over the seeds; PPO pools three trained models (30 runs).

| Controller | Waiting time (s) ↓ | Stopped vehicles ↓ | Speed (m/s) ↑ | Throughput (veh) ↑ |
|---|---|---|---|---|
| Fixed-time (SUMO default) | 6.895 ± 0.014 | 124.3 ± 0.3 | 6.23 | 9,292 |
| Cyclic 10 s | 0.432 ± 0.011 | 35.1 ± 0.8 | 7.63 | 9,332 |
| Q-learning | 0.518 ± 0.015 | 32.6 ± 1.3 | 8.38 | 9,359 |
| **PPO, shared policy (300k)** | **0.410 ± 0.026** | **21.4 ± 1.4** | **9.45** | **9,384** |

**Paired t-tests on the same seeds (training demand):**

| Comparison | Waiting time | Queue length | Speed | Throughput |
|---|---|---|---|---|
| PPO vs **cyclic 10 s** | −5.0 % (p = 0.021) | −39 % (p = 3 × 10⁻¹⁰) | +24 % | +0.56 % (p = 2.5 × 10⁻⁸) |
| PPO vs **Q-learning** | −20.8 % (p = 4 × 10⁻⁷) | −34.5 % (p = 7 × 10⁻⁹) | better | better |
| Q-learning vs **cyclic 10 s** | **+19.8 %, worse** (p = 3 × 10⁻⁷) | −7.1 % (p = 0.001) | +9.8 % | n/a |

> [!WARNING]
> **One honest wrinkle.** The 5 s cycle is marginally better on waiting time than the 10 s one (0.429 s against 0.432 s). Against the 5 s plan, PPO's waiting-time edge is 4.3 % at p = 0.051, which is **not established** at the 5 % level. Its queue-length (39 % lower, p = 5 × 10⁻¹⁰) and throughput (0.53 % higher, p = 5 × 10⁻¹⁰) advantages are.

> [!IMPORTANT]
> **How to read this table.**
> - Both learned controllers beat fixed-time by a wide margin, and so does a hand-written cyclic plan. The comparison that carries information is against the **10 s cycle**, not against fixed-time.
> - Waiting time saturates near zero on this grid once the network is not congested, so it stops separating the methods. Queue length, speed and throughput separate them better.
> - The ranking depends on the traffic level. At x1.2 the short cycles and Q-learning post low waiting times only because they leave 1,200-1,340 vehicles outside the network; PPO 600k single-demand leaves 3 there and keeps the queue at 55 against 120 for the 10 s cycle. See `comparison_analysis/REPORT.md` §4.7.

<details>
<summary><b>More figures</b> (generalisation across traffic levels, learning curves, SHAP)</summary>

<br>

<p align="center">
  <img src="comparison_analysis/outputs/fig2_scenarios.png" alt="Controllers compared across traffic scenarios" width="90%"><br>
  <sub>Controllers across traffic scenarios and demand levels.</sub>
</p>

<p align="center">
  <img src="comparison_analysis/outputs/fig6_convergence.png" alt="Learning curves of Q-learning and PPO on a common agent-step axis" width="75%"><br>
  <sub>Learning curves on a common x axis (agent-steps).</sub>
</p>

<p align="center">
  <img src="explainability/results/shap/single_s1/shap_beeswarm_phase1.png" alt="SHAP beeswarm of the PPO policy" width="65%"><br>
  <sub>SHAP beeswarm for the PPO policy: which observations push the light towards phase 1.</sub>
</p>

</details>

Every table, per-seed row, interval and caveat is in [`comparison_analysis/REPORT.md`](comparison_analysis/REPORT.md) and `comparison_analysis/outputs/`, and on the dashboard's Comparison, Significance and Data pages.

## See it first: the recorded viewer

`demo/` is a self-contained page that replays recorded SUMO episodes of the three controllers. **No Python, no SUMO, no internet.**

<p align="center">
  <img src="report/figures/gui_grid.png" alt="3D city view of the 4x4 grid replaying a recorded episode" width="80%">
</p>

1. Download or unzip the repository anywhere.
2. Open `demo/index.html` in Chrome, Edge, Firefox or Safari.
3. Pick Fixed-time, Q-learning or PPO to replay that controller's recorded episode. **Results** shows the measured table, **How it works** the method, and **3D view** opens the perspective view of the same episode.

If the browser refuses to load local files:

```bash
python -m http.server 8000 --directory demo   # then open http://localhost:8000
```

It is a replay of recorded state, not a live simulation. Details in [`demo/README.md`](demo/README.md).

## Results dashboard

`dashboard/` is a React front end with a FastAPI back end over the result files this repository commits. It answers the questions a reader of the report actually has: which controller wins on each demand pattern, by how much, whether the difference survives a paired test, how the policies learned, what the explainability analysis found, and which files every number came from.

It reads the CSV, JSON and text files on every request. It holds **no second copy of any number**, runs no simulation and trains nothing. SUMO is not needed.

Two terminals, from the repository root:

<table>
<tr><th>Backend (port 8000)</th><th>Frontend (port 5173)</th></tr>
<tr><td>

```bash
cd dashboard/backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

</td><td>

```bash
cd dashboard/frontend
npm install
npm run dev
```

Then open <http://localhost:5173>

</td></tr>
</table>

Check the API at <http://127.0.0.1:8000/api/health>. To run everything from one server, run `npm run build` in `dashboard/frontend` and start the backend alone. Pages and endpoints are listed in [`dashboard/README.md`](dashboard/README.md).

## Quick start

Python 3.10 or 3.11 and about 2 GB of disk for the RL libraries. SUMO comes from pip, so there is nothing to install system-wide.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .

python check_obs.py                # 16 agents, 11-value state, 2 green phases per junction
python run_checks.py               # every check in the repository, one PASS/FAIL table
python evaluate_all.py --libsumo   # fixed-time, cyclic-10s, Q-learning and PPO, same seeds
```

`evaluate_all.py` writes `results/comparison_long.csv`, `results/comparison_summary.csv` and a run manifest with the model checksums: an independent re-evaluation of the four methods on seeds 100-102. The tables used by the report and the dashboard are rebuilt from the per-package result files:

```bash
python comparison_analysis/build_comparison.py   # rebuilds comparison_analysis/outputs/
python comparison_analysis/verify_outputs.py     # re-derives every number from the source files
```

`verify_outputs.py` exits 0 with `ALL CHECKS PASSED` when the tables, improvement percentages, paired tests and compute-cost rows all trace back to the files that produced them. [`VERIFICATION.md`](VERIFICATION.md) lists every command that was executed and its result.

To open SUMO's own GUI, `python build_env.py` steps the network with random actions for 500 steps, and `traffic_env.make_env(use_gui=True)` does the same with a trained controller driving it.

## How it fits together

```mermaid
flowchart LR
    ENV["SUMO 4x4-Lucas grid<br/>16 junctions · 9,600 vehicles<br/><code>traffic_env.py</code>"]

    subgraph AGENTS["Controllers"]
        direction TB
        FT["Fixed-time<br/>Cyclic 5/10/15/30 s"]
        QL["Q-learning<br/>one Q-table per junction"]
        PPO["PPO<br/>one shared policy"]
    end

    EVAL["evaluate_all.py<br/>same seeds · same settings"]
    CMP["comparison_analysis<br/>tables · paired tests · figures"]
    XAI["explainability<br/>SHAP on the PPO policy"]

    subgraph OUT["What you read"]
        direction TB
        DASH["dashboard<br/>React + FastAPI"]
        DEMO["demo<br/>recorded viewer"]
        REP["report + slides"]
    end

    ENV --> FT
    ENV --> QL
    ENV --> PPO
    FT --> EVAL
    QL --> EVAL
    PPO --> EVAL
    PPO --> XAI
    EVAL --> CMP
    CMP --> DASH
    CMP --> REP
    XAI --> DASH
    ENV -. recorded episodes .-> DEMO
```

**Observation and action.** Eleven numbers per junction (green-phase one-hot, min-green flag, four lane densities, four queue lengths) and two actions (which green phase to serve next). **Reward:** `diff-waiting-time`, the change in the junction's accumulated waiting time.

## Explore the repository

Every folder has its own README with the commands for that part.

<table>
<tr>
<td width="50%" valign="top">
<a href="qlearning_agent/"><img src="assets/header_qlearning.gif" alt="qlearning_agent" width="100%"></a>
<sub><b>qlearning_agent/</b> training, tuning, baselines, surrogate explanations</sub>
</td>
<td width="50%" valign="top">
<a href="ppo_agent/"><img src="assets/header_ppo.gif" alt="ppo_agent" width="100%"></a>
<sub><b>ppo_agent/</b> shared-policy PPO, evaluation, bounded tuning</sub>
</td>
</tr>
<tr>
<td valign="top">
<a href="comparison_analysis/"><img src="assets/header_comparison.gif" alt="comparison_analysis" width="100%"></a>
<sub><b>comparison_analysis/</b> tables, data checks, significance, figures</sub>
</td>
<td valign="top">
<a href="explainability/"><img src="assets/header_explainability.gif" alt="explainability" width="100%"></a>
<sub><b>explainability/</b> SHAP explanations of the PPO policy</sub>
</td>
</tr>
<tr>
<td valign="top">
<a href="demo/"><img src="assets/header_demo.gif" alt="demo" width="100%"></a>
<sub><b>demo/</b> offline recorded viewer, 2D schematic and 3D city</sub>
</td>
<td valign="top">
<a href="dashboard/"><img src="assets/header_dashboard.gif" alt="dashboard" width="100%"></a>
<sub><b>dashboard/</b> results dashboard over the committed CSVs</sub>
</td>
</tr>
<tr>
<td valign="top">
<a href="results/"><img src="assets/header_results.gif" alt="results" width="100%"></a>
<sub><b>results/</b> seeded re-evaluation and run manifest</sub>
</td>
<td valign="top">
<a href="report/"><img src="assets/header_report.gif" alt="report" width="100%"></a>
<sub><b>report/</b> eleven-page report, PDF and editable DOCX</sub>
</td>
</tr>
<tr>
<td valign="top">
<a href="slides/"><img src="assets/header_slides.gif" alt="slides" width="100%"></a>
<sub><b>slides/</b> fifteen-slide deck, PPTX and PDF</sub>
</td>
<td valign="top">
<a href="docs/"><img src="assets/header_docs.gif" alt="docs" width="100%"></a>
<sub><b>docs/</b> data dictionary and requirements matrix</sub>
</td>
</tr>
</table>

<details>
<summary><b>Full file tree</b></summary>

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
└── assets/                     README header animations
```

`docs/DATA_DICTIONARY.md` describes every result file column by column; it still names the old per-member folders in its paths, while the columns and the files are the same.

</details>

## The report and the deck

| File | What it is |
|---|---|
| [`report/Adaptive_Traffic_Signal_Report.pdf`](report/Adaptive_Traffic_Signal_Report.pdf) | the report, eleven A4 pages |
| [`report/Adaptive_Traffic_Signal_Report.docx`](report/Adaptive_Traffic_Signal_Report.docx) | the same report, editable |
| [`slides/Adaptive_Traffic_Signal_Presentation.pptx`](slides/Adaptive_Traffic_Signal_Presentation.pptx) | the deck, 15 slides, editable |
| [`slides/Adaptive_Traffic_Signal_Presentation.pdf`](slides/Adaptive_Traffic_Signal_Presentation.pdf) | the deck as PDF |

The report, the deck, the tables and the dashboard are all built on the same ten-seed evaluation, so the numbers in the documents and the numbers in the result files are the same numbers. The waiting-time contrast against the 10 s cycle is p = 0.021; against the marginally lower 5 s plan it is 4.3 % at p = 0.051 and is not established, and the documents say so in those words. [`comparison_analysis/REPORT.md`](comparison_analysis/REPORT.md) §4.5 carries the test table.

## How the numbers were produced

| | |
|---|---|
| **Network** | `sumo_rl/nets/4x4-Lucas/4x4.net.xml`: 16 signalised junctions |
| **Demand** | `4x4c1c2c1c2.rou.xml`, 9,600 vehicles released in the first 3,600 s. Generalisation runs use `4x4c1.rou.xml` (stochastic flows), `4x4c2.rou.xml` (same volume, different distribution) and SUMO's `--scale` at 0.8 and 1.2 |
| **Episode** | 3,600 s, `min_green = 5 s`, `delta_time = 5 s`: 720 decisions per junction, 11,520 agent-steps per episode |
| **Metrics** | `mean_waiting` is a *current stop time* (`traci.vehicle.getWaitingTime`), not a trip delay; `mean_queue` counts halting vehicles; `mean_speed`; `throughput`; `final_backlogged` for vehicles that never entered the network. Definitions in `docs/DATA_DICTIONARY.md` |
| **Statistics** | Paired t-tests over the evaluation seeds, with Cohen's dz and a 95 % interval. A difference is called established only when p < 0.05. Seeds are shared by every controller, so the same seed means the same traffic |

## What the numbers do not say

- Waiting time is a stop time, not a trip delay, so it cannot be compared with a queueing-theory average delay, and it is small in absolute terms on this grid.
- Ten seeds is enough to establish large differences, not small ones; the intervals are in `comparison_analysis/outputs/significance.csv`.
- The default fixed-time program is a weak baseline. Most of the improvement over it comes from the baseline, not from learning.
- Two demand files are the weakest scenarios and are flagged as such; no claim rests on them.
- The explanations are post-hoc: SHAP describes the policy, it does not prove the policy reasons the way a human would.

## Who wrote what

The project was split by role. [`docs/REQUIREMENTS_MATRIX.md`](docs/REQUIREMENTS_MATRIX.md) maps every requirement to the file that satisfies it and to the evidence it was run.

| Role | Part | Where it lives |
|---|---|---|
| 1 | Environment and multi-agent design | `traffic_env.py`, `sumo_rl/`, `check_obs.py`, `build_env.py` |
| 2 | Q-learning and its surrogate explanations | `qlearning_agent/` |
| 3 | PPO with a shared policy | `ppo_agent/` |
| 4 | Evaluation, comparison and significance | `comparison_analysis/`, `dashboard/` |
| 5 | SHAP explanations of the PPO policy | `explainability/` |
| 6 | Demo, GUI and the report | `demo/`, `report/`, `slides/` |

`sumo_rl/` is the upstream [`LucasAlegre/sumo-rl`](https://github.com/LucasAlegre/sumo-rl) package, not our code; one line in `sumo_rl/environment/env.py::encode()` is changed so the Q-table key is hashable. Everything else is ours.

## Cite and licence

Code is released under the [MIT licence](LICENSE). `sumo_rl/` keeps its own upstream licence and citation, see [`CITATION.bib`](CITATION.bib). The networks under `sumo_rl/nets/` come from `sumo-rl` and their original sources; the RESCO networks carry their own licences in their folders.

<p align="center">
  <sub>Built with SUMO · sumo-rl · Stable-Baselines3 · SHAP · React · FastAPI</sub>
</p>
