# Adaptive Traffic Signal Control with Reinforcement Learning

A 4x4 urban grid (SUMO's `4x4-Lucas` network, 16 signalised junctions) controlled by two
reinforcement-learning techniques and compared against fixed-time and cyclic baselines.

The project is a course assignment split by role. Each member works in his own folder and the
folders do not import from each other; the shared environment is `traffic_env.py` and the
`sumo_rl/` library.

| Folder | What is there |
|---|---|
| `sumo_rl/` | The `sumo-rl` environment library used by every experiment, plus the networks and route files in `sumo_rl/nets/4x4-Lucas/`. |
| `traffic_env.py` | The shared environment factory: network, route file, `min_green=5`, `delta_time=5`, 3600 s episodes. |
| `member2/` | Tabular Q-learning, its training and evaluation, and the explainable-AI analysis (surrogate trees, permutation importance). Also evaluates the fixed-time, cyclic and random baselines. See `member2/README_member2.md`. |
| `member3/` | PPO with one shared policy over the 16 traffic lights, training, evaluation on other demand patterns and traffic levels, learning curves. See `member3/README_member3.md`. |
| `member4/` | Evaluation and comparison of both techniques: one unified table, paired significance tests, convergence and compute cost, the report figures and the report section. See `member4/README_member4.md`. |
| `member5/` | SHAP explanations of the PPO policy (member 3's models), with faithfulness, stability and direction tests. See `member5/README_member5.md`. |
| `docs/` | `DATA_DICTIONARY.md`: every result file in the repository, column by column. |
| `dashboard/` | React + FastAPI dashboard over the result files: comparison per demand pattern, significance tests, learning curves, SHAP findings, data audit. Needs no SUMO. See `dashboard/README.md`. |

## Environment and multi-agent design

`traffic_env.make_env()` is the one environment every experiment uses.

- **Network** `sumo_rl/nets/4x4-Lucas/4x4.net.xml`: a 4x4 grid, 16 signalised junctions.
- **Demand** `sumo_rl/nets/4x4-Lucas/4x4c1c2c1c2.rou.xml`: 9600 vehicles released in the first
  3600 s, counted from the flow definitions by `member4/check_route_files.py`. Two other demand
  files are used for the generalisation test: `4x4c1.rou.xml` (stochastic flows) and
  `4x4c2.rou.xml` (also 9600 vehicles in the first 3600 s, distributed differently over the
  entries).
- **Timing** `num_seconds=3600`, `min_green=5`, `delta_time=5`: one episode is 720 decisions per
  junction, 11,520 agent-steps in total.
- **Agents** one per junction, 16 in total. Q-learning keeps one table per junction; PPO uses a
  single policy shared by all 16 junctions (parameter sharing).
- **Observation, 11 numbers** green-phase one-hot (2), min-green flag (1), density of the
  junction's 4 lanes, queue length of the same 4 lanes
  (`sumo_rl/environment/observations.py`).
- **Action, 2 values** which green phase to serve next (`sumo_rl/environment/env.py`).
- **Reward** `diff-waiting-time`, the default: the change in the junction's accumulated waiting
  time caused by the step.
- **Metrics** `mean_waiting` (current stop time per vehicle, `traci.vehicle.getWaitingTime`),
  `mean_queue` (halting vehicles), `mean_speed`, `throughput`, `final_backlogged` (vehicles that
  never entered the network). `member4/REPORT_member4.md` section 4.1 defines each one and says
  what each metric can and cannot show.

The Q-learning agent discretises that observation into a table key
`(phase, min_green, 8 density/queue bins of 10 levels)`; the 8 numbers appear as `state_2` ...
`state_9` in `member2/outputs/decision_log.csv`.

### What is ours and what is upstream

`sumo_rl/` is the upstream `LucasAlegre/sumo-rl` package, not code we wrote: its `__version__`
says 1.4.5 and it matches upstream's main branch. One line is changed, in
`sumo_rl/environment/env.py::encode()`, where the phase index is reduced to a scalar
(`[0][0]` instead of `[0]`) so that the Q-table key is hashable; four config files under
`sumo_rl/nets/` differ from upstream only in line endings. Everything else is ours:
`traffic_env.py`, `member2/` ... `member5/`, and the `4x4-Lucas` network and route files that come
with `sumo-rl`.

## Results

`member4/REPORT_member4.md` is the evaluation and comparison section of the report: the tables,
the figures in `member4/outputs/`, and the honest reading of them, including where the methods do
not differ and where the data is too thin to say.

Short version on the training demand (ten evaluation seeds, 100-109): the default fixed-time
program averages 6.90 s of waiting per vehicle and 124.3 halting vehicles; a hand-written 5 s
cyclic plan reaches 0.43 s and 34.9; Q-learning 0.52 s and 32.6; PPO 0.41 s and 21.4. Against the
best cyclic plan PPO's advantages are established on all three metrics (waiting -5.0%, p = 0.021;
queue -39%; throughput +0.56%), and Q-learning is significantly worse on waiting time (+19.8%).
The ranking depends on the traffic level: at x0.8 the 10 s cycle has the lowest waiting time, and
at x1.2 the short cycles and Q-learning post low waiting times only because they leave 1,200-1,340
of ~12,000 vehicles outside the network, where PPO 600k single-demand keeps throughput and a third
of the queue. Section 4.7 of the report has the numbers.

Explainability, from `member5/RESULTS_member5.md`: on the PPO models, density features carry
70-84% of the total |SHAP| for the probability of picking phase 1, and the policy agrees with the
plain rule "give green to the busier pair of lanes" in 88.5-99.2% of decisions. Q-learning's
surrogate explanations reach a mean held-out fidelity of 0.84 against a 0.54 majority baseline,
with three of the 16 junctions too low to trust (`member2/outputs/xai_summary.txt`).

## Demo and dashboard

Two things can be shown, and they answer different questions.

`dashboard/` is a React frontend with a FastAPI backend over the result files in this repository.
It shows the comparison per demand pattern with the run-to-run spread, the paired significance
tests with their intervals, the learning curves and compute cost, the SHAP findings, and an audit
page listing every file it reads with the project's own consistency checks. It reads the
committed CSVs, so it needs no SUMO and no GPU. Two commands, in `dashboard/README.md`:

```powershell
cd dashboard\backend  && pip install -r requirements.txt && python -m uvicorn app.main:app --port 8000
cd dashboard\frontend && npm install && npm run dev
```

For the simulator itself, SUMO's own GUI:

- `build_env.py` opens `4x4.net.xml` in `sumo-gui` and steps it with random actions for 500 steps,
  which shows the 16 junctions switching.
- `traffic_env.make_env(use_gui=True)` gives the same view with a trained controller driving it.
  The member scripts hard-code `use_gui=False`, so the GUI is started from the command line, not
  from inside them.

## Requirements

Python 3.11 and SUMO. `requirements.txt` is the install list for the whole project. SUMO appears as
four packages (`eclipse-sumo`, `libsumo`, `sumolib`, `traci`) and they must all be the same
release, which is why the file pins 1.29.0 for all four. The numerical and plotting libraries are
pinned to the versions recorded in `requirements_member2.txt`; the PPO and SHAP libraries are given
as minimum versions because no exact version was recorded for them.

`requirements_member2.txt` is the raw `pip freeze` of member 2's Windows machine and is kept for
reference only: it mixes SUMO 1.20 (`eclipse-sumo`, `traci`, `sumolib`) with `libsumo` 1.29, and it
points `sumo-rl` at a fork commit. Use `requirements.txt`.

## Running it

From the repository root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

`pip install -e .` installs the `sumo_rl` package in this repository, so the environment library
is the one the experiments used.

Then follow the README of the folder you need:

| Folder | Command | Needs SUMO |
|---|---|---|
| `member2/` | `python -m member2.verify_setup`, then `python -m member2.run_all` | yes |
| `member3/` | `python -m member3.train_ppo --timesteps 300000 --seed 1 --libsumo`, then `python -m member3.eval_ppo --model member3/models/ppo_4x4_300000_s1.zip --libsumo` | yes |
| `member4/` | `python member4/build_comparison.py`, then `make_plots.py`, `convergence_and_cost.py`, `verify_outputs.py` | no |
| `member5/` | `python -m member5.validate_policy --model member3/models/ppo_4x4_300000_s1.zip --expected member3/outputs/eval_ppo_4x4_300000_s1.csv`, then `python -m member5.shap_ppo --model ... --tag single_s1`, then `python -m member5.compare_models` | yes |
| `dashboard/` | `python -m uvicorn app.main:app --port 8000` in `dashboard/backend`, `npm run dev` in `dashboard/frontend` | no |

`member4/` needs no simulator: it reads the result files that are committed in
`member2/outputs/` and `member3/outputs/`, and `member4/verify_outputs.py` exits 0 only when every
number in its tables traces back to them.

```powershell
python member4\build_comparison.py
python member4\make_plots.py
python member4\convergence_and_cost.py
python member4\verify_outputs.py
```
