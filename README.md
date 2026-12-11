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

## Results

`member4/REPORT_member4.md` is the evaluation and comparison section of the report: the tables,
the figures in `member4/outputs/`, and the honest reading of them, including where the methods do
not differ and where the data is too thin to say.

Short version on the training demand (evaluation seeds 100-102): the default fixed-time program
averages 6.91 s of waiting per vehicle and 124.6 halting vehicles; a hand-written 10 s cyclic plan
reaches 0.43 s and 34.7; Q-learning 0.52 s and 32.8; PPO 0.40 s and 20.9. Against the best cyclic
plan PPO's queue-length and throughput advantages are statistically established, its waiting-time
advantage is not, and Q-learning is significantly worse on waiting time.

## Running it

Python 3.11 with SUMO. From the repository root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install eclipse-sumo libsumo==1.29.0
pip install -e .
pip install stable-baselines3 supersuit matplotlib scipy pandas
```

Then follow the README of the folder you need. `member4/` needs no simulator: it reads the result
files that are committed in `member2/outputs/` and `member3/outputs/`.

```powershell
python member4\build_comparison.py
python member4\make_plots.py
python member4\convergence_and_cost.py
python member4\verify_outputs.py
```
