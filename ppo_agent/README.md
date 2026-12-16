# Member 3: PPO (multi-agent, shared policy)

One PPO policy controls all 16 traffic lights of the `4x4-Lucas` grid (parameter sharing:
every light is one agent, all agents use the same neural network). Built on `sumo-rl`,
Stable-Baselines3 and SuperSuit. Same network, route file, timing and metrics as the rest of the team
(`traffic_env.py`: `min_green=5`, `delta_time=5`).

## Setup (Windows, Python 3.11)

Run from the repository root.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install eclipse-sumo libsumo==1.29.0
pip install -e .
pip install stable-baselines3 supersuit matplotlib
```

`--libsumo` makes training and evaluation about 12x faster on our machine (27 -> 325 timesteps/s).
Leave it out if libsumo is not installed or is blocked.

## Files

| File | Purpose |
|---|---|
| `train_ppo.py` | Train PPO. Saves the model, a learning-curve CSV and the training time. |
| `eval_ppo.py` | Evaluate a trained model (3600 s episodes; seeds 100-109 on the training demand, 100-104 at other traffic levels, 100-102 on other demand files). Same metrics as `qlearning_agent/evaluate.py`. |
| `plot_learning.py` | Learning curves + convergence summary from `progress_*.csv`. |
| `models/` | Trained models (`.zip`). |
| `outputs/` | `progress_*.csv`, `eval_*.csv`, `training_time.txt`, `learning_curves.png`, `convergence_summary.csv`. |

## Run

```powershell
# 1) quick check that everything works (about 20 s with --libsumo)
python -m ppo_agent.train_ppo --timesteps 5000 --seconds 1000 --libsumo

# 2) standard run: one demand pattern, about 15 min
python -m ppo_agent.train_ppo --timesteps 300000 --seconds 3600 --seed 1 --libsumo

# 3) multi-demand run: alternates 3 demand files (12 chunks), about 30 min
python -m ppo_agent.train_ppo --timesteps 600000 --seconds 3600 --seed 1 --libsumo --cycles 4 --train-routes sumo_rl/nets/4x4-Lucas/4x4c1c2c1c2.rou.xml sumo_rl/nets/4x4-Lucas/4x4c1.rou.xml sumo_rl/nets/4x4-Lucas/4x4c2.rou.xml

# evaluate (training demand)
python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo
# other demand file / other traffic level
python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo --route sumo_rl/nets/4x4-Lucas/4x4c2.rou.xml
python -m ppo_agent.eval_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --libsumo --scale 1.2

# plots
python -m ppo_agent.plot_learning
```

1 environment step = 16 timesteps (one per traffic light). One 3600 s episode = 720 env steps = 11,520 timesteps.

Loading a model elsewhere (e.g. for XAI): `PPO.load("ppo_agent/models/ppo_4x4_300000_s1.zip", device="cpu")`;
input = one agent's observation (11 numbers), output = action 0 or 1 (which green phase to select).

## Agent definition

- **Agent:** one per traffic light (16), all sharing one policy.
- **State (11):** current green phase (one-hot), min-green flag, density and queue per incoming lane (default `sumo-rl`).
- **Action (2):** next green phase.
- **Reward:** default `sumo-rl` reward (change in accumulated waiting time).
- **Algorithm:** PPO, `MlpPolicy`, lr 3e-4, gamma 0.99, `n_steps=128`, `batch_size=256`, CPU.

## Results (mean of the evaluation seeds; lower is better for waiting / queue / backlog)

Models are named `<timesteps>_s<training seed>`; `_multi` = trained on 3 demand files in turn.
`ppo_4x4_300000.zip` (no suffix) is the first run, training seed 42; its evaluation on the training demand is `outputs/eval_summary_ppo.csv`.
Each training run is one model; numbers below are per model.

**Training demand (x1.0)**

| Model | Avg waiting | Avg queue | Throughput |
|---|---|---|---|
| 300k, seeds 42 / 1 / 2 | 0.403 / 0.412 / 0.415 | 21.0 / 21.5 / 21.6 | 9382 / 9385 / 9385 |
| 600k single, seeds 1 / 2 | 0.460 / 0.464 | 21.8 / 22.4 | 9389 / 9386 |
| 600k multi, seeds 1 / 2 | 0.594 / 0.476 | 24.0 / 23.0 | 9388 / 9385 |

Ten evaluation seeds (100-109). The spread over those seeds is small on this demand: the three
300k models land within 0.012 s of each other.

**Other demand files (avg waiting)**

| Model | c1 | c2 |
|---|---|---|
| 300k, seeds 42 / 1 / 2 | 0.848 / 0.827 / 0.835 | 0.895 / 1.046 / 0.968 |
| 600k single, seeds 1 / 2 | 0.981 / 0.861 | 2.154 / 1.185 |
| 600k multi, seeds 1 / 2 | 0.921 / 0.912 | 0.641 / 0.506 |

Three evaluation seeds (100-102).

Note: the multi models were trained on c1 and c2, so these two columns are not unseen demand for them.

**Other traffic levels, never trained on (5 seeds each)**

| Model | x0.8 waiting / queue | x1.2 waiting | x1.2 queue | x1.2 throughput | x1.2 left outside |
|---|---|---|---|---|---|
| 300k, seeds 42 / 1 / 2 | 0.233 / 9.3, 0.256 / 10.1, 0.222 / 8.9 | 1.442 / 1.416 / 1.599 | 144 / 138 / 154 | 10487 / 10271 / 9980 | 429 / 744 / 898 |
| 600k single, seeds 1 / 2 | 0.242 / 9.3, 0.275 / 10.3 | 1.027 / 1.124 | 50 / 60 | 11219 / 11176 | 0 / 6 |
| 600k multi, seeds 1 / 2 | 0.443 / 13.4, 0.255 / 9.6 | 1.319 / 1.283 | 98 / 124 | 11019 / 10552 | 11 / 448 |

At x1.2 the 300k models, which win on the training demand, leave 429-898 vehicles outside the
network and drop to about 10,000 vehicles arrived, while the 600k single-demand models keep
throughput at 11,176-11,219 with a third of the queue. Longer training pays off only where the
network saturates; section 4.7 of `comparison_analysis/REPORT_comparison_analysis.md` has the paired tests.

## Summary and limits

- Training converges in about 150-270k timesteps and then stays flat (see `learning_curves.png`, `convergence_summary.csv`).
- Single-pattern training is best on the training demand and stable across 3 training seeds (waiting 0.403-0.415 over ten evaluation seeds).
- Multi-demand training is clearly better on c2 and holds up better at x1.2 traffic in both seeds (smaller queue, higher throughput, fewer vehicles left waiting), at the cost of a somewhat higher waiting time on the training demand.
- At x1.2 the 600k single-demand models are the best of the seven: 1.03-1.12 s waiting, queue 50-60, throughput above 11,176 with almost nothing left outside. The 300k models, best at x1.0, degrade most.
- Waiting time alone is misleading when the network is overloaded (vehicles that cannot enter are not counted), so compare it together with queue, throughput and backlog.
- Only 2-3 training seeds per setting; differences between seeds are sometimes large (e.g. single 600k on c2: 1.19 vs 2.15; multi at x1.2: 11 vs 448 vehicles left waiting).
- The reward used for training (waiting-time change) is not identical to the evaluation metrics, so a higher reward does not always mean a lower average waiting time.
- `4x4c1c2.rou.xml` and `4x4c2c1.rou.xml` give the same demand as `4x4c1c2c1c2` and `4x4c2` for a 3600 s episode (route files are split into 20,000 s blocks), so they are not extra test patterns.
