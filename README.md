<p align="center"><img src="assets/header_main.gif" width="100%"></p>

<h1 align="center">Adaptive Traffic Signal Control with Reinforcement Learning</h1>

<p align="center">A 4x4 urban grid in SUMO with 16 signalised junctions, controlled by tabular Q-learning and a shared-policy PPO agent, explained with XAI and SHAP, and compared against SUMO's fixed-time program and hand-written cyclic plans.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="Stable-Baselines3" src="https://img.shields.io/badge/stable--baselines3-2.x-22C55E">
  <img alt="React" src="https://img.shields.io/badge/react-18-38BDF8?logo=react&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-059669?logo=fastapi&logoColor=white">
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-F59E0B">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center">
  <a href="#results">Results</a> &middot;
  <a href="#demo">Demo</a> &middot;
  <a href="#dashboard">Dashboard</a> &middot;
  <a href="#run-the-experiments">Run</a> &middot;
  <a href="#repository-map">Structure</a> &middot;
  <a href="#what-the-numbers-do-not-say">Limits</a>
</p>

---

<a id="why"></a>
## Why this project

A fixed-time plan splits every cycle equally between the two green phases, whether or not there is anyone waiting on the other approach. On a 4x4 grid with uneven demand that means green time goes to empty lanes while the loaded approach queues. Hand-written cyclic plans do better than the SUMO default, but they are still blind: the same split runs at 3 p.m. and at rush hour. This repository asks a narrow question with a measurable answer: how much of that wasted green time can a controller recover if it reads the queues and chooses the phase itself, and what does the learned policy actually key on when it decides?

Two learned controllers are trained and compared against three non-learning baselines on the same seeds, the same demand and the same measurement code path. Nothing is reported as an improvement unless a paired test over the ten evaluation seeds supports it.

---

<a id="controllers"></a>
## The controllers

| Controller | What decides the phase | Why it is in the comparison |
|---|---|---|
| Fixed-time (SUMO default) | SUMO's built-in program, equal green split | The reference every other row is measured against |
| Cyclic 5 / 10 / 15 / 30 s | Hand-written plan that switches every N seconds | The strongest non-learning baseline; 10 s is the one used for the headline contrast |
| Seeded random | Uniform choice between the two green phases | Floor: shows how much of the gain is simply "not fixed-time" |
| Q-learning | One Q-table per junction, epsilon-greedy over the 11-value state | Tabular learning, no function approximation |
| PPO, shared policy | One neural policy used by all 16 junctions | Function approximation with a single set of weights for the whole grid |

---

<a id="results"></a>
## Results

Ten evaluation seeds (100 to 109) on the training demand, one measurement code path, 346 runs in total.

| Controller | Waiting time (s) | Stopped vehicles | Speed (m/s) | Throughput (veh) |
|---|---|---|---|---|
| Fixed-time (SUMO default) | 6.895 &plusmn; 0.014 | 124.3 &plusmn; 0.3 | 6.23 | 9,292 |
| Cyclic 10 s | 0.432 &plusmn; 0.011 | 35.1 &plusmn; 0.8 | 7.63 | 9,332 |
| Q-learning | 0.518 &plusmn; 0.015 | 32.6 &plusmn; 1.3 | 8.38 | 9,359 |
| **PPO, shared policy (300k)** | **0.410 &plusmn; 0.026** | **21.4 &plusmn; 1.4** | **9.45** | **9,384** |

> **What this means.** PPO cuts average waiting from 6.895 s to 0.410 s against the SUMO default, and it beats the best hand-written plan on stopped vehicles (21.4 against 35.1) and speed (9.45 against 7.63 m/s). Against the 10 s cycle its waiting-time edge is 5.0 % (p = 0.021), its queue-length edge is 39 % (p = 3e-10), speed is 24 % higher and throughput 0.56 % higher. Against Q-learning it is 20.8 % better on waiting time and 34.5 % better on queue length. Q-learning itself is 19.8 % worse than the 10 s cycle on waiting time but better on queue length (7.1 %) and speed (9.8 %).

> [!WARNING]
> The 5 s cycle is marginally better on waiting time than the 10 s cycle (0.429 s against 0.432 s), and against that plan PPO's waiting-time edge is 4.3 % at p = 0.051, which is **not established**. Its queue-length and throughput advantages over the 5 s plan are. Most of the gain over fixed-time comes from the baseline being weak, not from learning. Read [what the numbers do not say](#what-the-numbers-do-not-say) before quoting any of this.

Every number in that table is re-derived from the result files by `python comparison_analysis/verify_outputs.py`, which exits 0 only when all of its checks pass.

---

<a id="demo"></a>
## Look at it first: the demo viewer

<p align="center"><img src="assets/header_demo.gif" width="800"></p>

The viewer replays recorded episodes in the browser. No Python, no SUMO, no install, no internet connection.

1. Open `demo/index.html` (double-click it, or run `python -m http.server 8000 --directory demo` and go to <http://localhost:8000> if your browser blocks local files).
2. Pick a controller on the right: fixed-time, Q-learning or PPO. The Scene tab animates the 16 junctions, the four approach lanes and the signal state at every one of them.
3. Switch to the Results tab for the measured comparison, or to How it works for the replay mechanics. `demo/view3d.html?method=ppo` opens the separate 3D city view.

<!-- screenshot placeholder: demo Scene tab playing a PPO replay, save as demo/assets/scene_ppo.gif -->

---

<a id="dashboard"></a>
## Results dashboard

<p align="center"><img src="assets/header_dashboard.gif" width="800"></p>

A React front end over a FastAPI back end that reads the committed result files on every request. SUMO is not needed to run it.

**Windows PowerShell**, two terminals:

```powershell
# terminal 1: the API on 8000
cd dashboard\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
# terminal 2: the UI on 5173
cd dashboard\frontend
npm install
npm run dev
```

**Linux / macOS**, two terminals:

```bash
# terminal 1: the API on 8000
cd dashboard/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

```bash
# terminal 2: the UI on 5173
cd dashboard/frontend
npm install
npm run dev
```

Then open <http://localhost:5173>. If you would rather run one server, build the front end once and let the API serve it:

```bash
cd dashboard/frontend && npm run build
cd ../backend && python -m uvicorn app.main:app --port 8000   # then open http://localhost:8000
```

Pages: Overview, Comparison, Significance, Learning, Explainability, Data. The endpoint list and the page-by-page notes are in [dashboard/README.md](dashboard/README.md).

<!-- screenshot placeholders, one per page: dashboard/docs/overview.png, comparison.png, significance.png, learning.png, explainability.png, data.png -->

---

<a id="run-the-experiments"></a>
## Run the experiments

Python 3.10 or 3.11. The pinned file targets 3.11; on 3.10 some pins do not resolve, so use 3.11 if you can.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .                     # installs the sumo_rl package in this repository
```

> [!NOTE]
> On Windows, if Application Control or a Group Policy blocks `.venv\Scripts\pip.exe` (`Program 'pip.exe' failed to run ... An Application Control policy has blocked this file`), use `python -m pip` instead: `python -m pip install -r requirements.txt` and `python -m pip install -e .`. Use `python -m pip` for every pip command from then on. The same applies to any other console script in `.venv\Scripts` that is blocked: run it as `python -m <module>` instead. This is a policy on the machine, not a problem in this repository.

> [!IMPORTANT]
> `requirements.txt` covers everything except PPO training. Training PPO also needs `supersuit`, which pulls in `tinyscaler`, a C extension that has no Windows wheel for Python 3.13:
>
> ```bash
> python -m pip install -r requirements-ppo.txt
> ```
>
> On Windows use Python 3.11 or 3.12 for PPO training. Everything else here (the checks, `evaluate_all.py`, the comparison, SHAP, the dashboard, the demo) installs and runs without it.

> [!TIP]
> Tested on Python 3.11.18. The pins in `requirements.txt` target 3.11; on Windows use 3.11 or 3.12 for the full set, because a few optional packages have no wheels beyond 3.12. Python 3.14 is not tested here.
>
> If a build step stops with a `UnicodeDecodeError` and a `charmap` codec, set the interpreter to UTF-8 first: `$env:PYTHONUTF8="1"` in PowerShell, then run the pip command again. It is a locale default on the machine, not a repository problem.

```bash
python check_obs.py                  # the simulator starts: 16 agents, 11-value state, 2 green phases
python run_checks.py                 # every check in the repository, one PASS/FAIL table
python evaluate_all.py --libsumo     # fixed-time, cyclic-10s, Q-learning and PPO, same seeds
```

```bash
python comparison_analysis/build_comparison.py   # rebuilds comparison_analysis/outputs/
python comparison_analysis/verify_outputs.py     # re-derives every number; ends ALL CHECKS PASSED
```

`run_checks.py` should end with `13/13 checks passed` and `verify_outputs.py` with `ALL CHECKS PASSED`. `evaluate_all.py --libsumo` writes `results/comparison_long.csv` and `results/comparison_summary.csv`.

> **Note.** `python -m qlearning_agent.run_all --quick` is a smoke test: it overwrites the outputs in `qlearning_agent/outputs/` with a short run. Restore them with `git checkout -- qlearning_agent/outputs` before rebuilding the comparison tables, otherwise `verify_outputs.py` will report that the published numbers cannot be re-derived.

---

<a id="architecture"></a>
## Architecture

```mermaid
flowchart LR
    A["SUMO 4x4 grid<br/>16 signalised junctions"] --> B["traffic_env.py<br/>11-value state, 2 green phases,<br/>diff-waiting-time reward"]
    B --> C["Q-learning agent<br/>one Q-table per junction"]
    B --> D["PPO agent<br/>one shared policy"]
    C --> E["evaluate_all.py<br/>same seeds, same metrics"]
    D --> E
    E --> F["results/<br/>comparison CSVs + run manifest"]
    F --> G["comparison_analysis/<br/>tables, paired tests, figures"]
    F --> H["dashboard/<br/>React + FastAPI"]
    F --> I["demo/<br/>recorded viewer"]
    D --> J["explainability/<br/>SHAP on the PPO policy"]
    G --> K["report/ and slides/"]
```

---

<a id="repository-map"></a>
## Repository map

<details>
<summary>Click to expand the tree, each folder links to its own README</summary>

```text
.
&#9500;&#9472;&#9472; traffic_env.py              the one environment factory: network, demand, min_green, delta_time, 3600 s
&#9500;&#9472;&#9472; sumo_setup.py               sets SUMO_HOME from the pip-installed SUMO package
&#9500;&#9472;&#9472; build_env.py                builds the environment and steps it 500 times (SUMO GUI)
&#9500;&#9472;&#9472; check_obs.py                prints the observation layout of one junction
&#9500;&#9472;&#9472; evaluate_all.py             one evaluation script: every method, same seeds, one comparison CSV
&#9500;&#9472;&#9472; run_checks.py               one command that runs every check in the repository
&#9500;&#9472;&#9472; sumo_rl/                    the sumo-rl environment library and the networks in sumo_rl/nets/
&#9500;&#9472;&#9472; qlearning_agent/            Q-learning: training, tuning, baselines, XAI surrogates, plots
&#9500;&#9472;&#9472; ppo_agent/                  PPO: training, evaluation, learning curves, bounded tuning
&#9500;&#9472;&#9472; comparison_analysis/        comparison tables, data checks, significance, figures, report section
&#9500;&#9472;&#9472; explainability/             SHAP explanations of the PPO policy
&#9500;&#9472;&#9472; demo/                       recorded viewer: 2D schematic, separate 3D city view, results tab
&#9500;&#9472;&#9472; dashboard/                  results dashboard: React front end + FastAPI back end over the CSVs
&#9500;&#9472;&#9472; results/                    the evaluate_all.py re-evaluation and its run manifest
&#9500;&#9472;&#9472; report/                     the report (PDF + editable DOCX) and its figures
&#9500;&#9472;&#9472; slides/                     the presentation (PPTX + PDF)
&#9500;&#9472;&#9472; docs/                       the data dictionary and the requirements matrix
&#9492;&#9472;&#9472; assets/                     the animated banners and the script that draws them
```

| Folder | One line |
|---|---|
| [qlearning_agent](qlearning_agent/README.md) | Q-learning: training, tuning, the baselines it is measured against, and the surrogate explanations |
| [ppo_agent](ppo_agent/README.md) | PPO: the shared policy, its training runs, models and learning curves |
| [comparison_analysis](comparison_analysis/README.md) | Turns the result CSVs into tables, paired tests and figures; verifies every published number |
| [explainability](explainability/README.md) | SHAP explanations of the PPO policy, with its own stability and faithfulness tests |
| [demo](demo/README.md) | The offline recorded viewer: 2D schematic, 3D city view, results tab |
| [dashboard](dashboard/README.md) | React + FastAPI results dashboard over the committed result files |
| [results](results/README.md) | The re-evaluation tables and the run manifest that records how they were produced |
| [report](report/README.md) | The written report, PDF and editable DOCX, with its figures |
| [slides](slides/README.md) | The 15-slide deck, PPTX and PDF |
| [docs](docs/README.md) | The data dictionary and the requirements matrix |

</details>

---

<a id="how-the-numbers-were-produced"></a>
## How the numbers were produced

| Item | Value |
|---|---|
| Network | `sumo_rl/nets/4x4-Lucas/4x4.net.xml`, 16 signalised junctions |
| Demand | `4x4c1c2c1c2.rou.xml`, 9,600 vehicles released in the first 3,600 s |
| Episode | 3,600 s, `min_green = 5 s`, `delta_time = 5 s`, so 720 decisions per junction and 11,520 agent-steps per episode |
| Observation | 11 numbers per junction: green-phase one-hot, min-green flag, 4 lane densities, 4 queue lengths |
| Action | 2 green phases |
| Reward | `diff-waiting-time` |
| Metrics | average waiting time per vehicle, stopped vehicles, average speed, throughput, final backlogged |
| Statistics | 346 runs; ten evaluation seeds (100 to 109) on the training demand, five at other traffic levels (x0.8, x1.2), three on other demand files; paired t-tests, Cohen's dz, 95 % interval; a difference counts as established only when p < 0.05 |

---

<a id="what-the-numbers-do-not-say"></a>
## What the numbers do not say

- Waiting time here is a **stop time per vehicle**, not a trip delay. It is not comparable with journey-time numbers from other papers.
- Ten seeds establish large differences and nothing small. The PPO waiting-time edge over the 5 s plan is exactly the kind of difference ten seeds cannot settle, which is why it is reported as not established.
- Most of the gain over the SUMO default comes from the default being weak. The honest comparison is the one against the 10 s and 5 s cycles, and there the picture is narrower.
- SHAP values are **post-hoc** explanations of a policy that was already trained. They describe what the network responds to, not why it is a good controller.
- Two of the demand files are the weakest scenarios in the study; conclusions on them are the least supported.
- The cyclic plans were hand-written for this network. A tuned plan from a signal-timing tool would be a harder baseline than any row here.

---

<a id="roles"></a>
## Roles

| Role | Scope | Where |
|---|---|---|
| 1 | Environment and multi-agent design | `traffic_env.py`, `sumo_rl/`, `check_obs.py`, `build_env.py` |
| 2 | Q-learning and surrogate XAI | `qlearning_agent/` |
| 3 | PPO shared policy | `ppo_agent/` |
| 4 | Evaluation, comparison, significance | `comparison_analysis/`, `dashboard/` |
| 5 | SHAP explanations | `explainability/` |
| 6 | Demo, GUI, report | `demo/`, `report/`, `slides/` |

---

<a id="license"></a>
## License and credit

MIT, see [LICENSE](LICENSE). The environment library in `sumo_rl/` is upstream work by Lucas Alegre ([LucasAlegre/sumo-rl](https://github.com/LucasAlegre/sumo-rl)), not ours; cite it as described in [CITATION.bib](CITATION.bib). One line in `sumo_rl/environment/env.py::encode()` was changed so that the Q-table key is hashable, and that change is the only one made to the upstream code. The networks under `sumo_rl/nets/4x4-Lucas/` come with that library.
