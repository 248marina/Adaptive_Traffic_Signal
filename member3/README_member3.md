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
| `eval_ppo.py` | Evaluate a trained model (seeds 100-102, 3600 s). Same metrics as `member2/evaluate.py`. |
| `plot_learning.py` | Learning curves + convergence summary from `progress_*.csv`. |
| `models/` | Trained models (`.zip`). |
| `outputs/` | `progress_*.csv`, `eval_*.csv`, `training_time.txt`, `learning_curves.png`, `convergence_summary.csv`. |

## Run

```powershell
# 1) quick check that everything works (about 20 s with --libsumo)
python -m member3.train_ppo --timesteps 5000 --seconds 1000 --libsumo

# 2) standard run: one demand pattern, about 15 min
python -m member3.train_ppo --timesteps 300000 --seconds 3600 --seed 1 --libsumo

# 3) multi-demand run: alternates 3 demand files (12 chunks), about 30 min
python -m member3.train_ppo --timesteps 600000 --seconds 3600 --seed 1 --libsumo --cycles 4 --train-routes sumo_rl/nets/4x4-Lucas/4x4c1c2c1c2.rou.xml sumo_rl/nets/4x4-Lucas/4x4c1.rou.xml sumo_rl/nets/4x4-Lucas/4x4c2.rou.xml

# evaluate (training demand)
python -m member3.eval_ppo --model member3/models/ppo_4x4_300000_s1.zip --libsumo
# other demand file / other traffic level
python -m member3.eval_ppo --model member3/models/ppo_4x4_300000_s1.zip --libsumo --route sumo_rl/nets/4x4-Lucas/4x4c2.rou.xml
python -m member3.eval_ppo --model member3/models/ppo_4x4_300000_s1.zip --libsumo --scale 1.2

# plots
python -m member3.plot_learning
```

1 environment step = 16 timesteps (one per traffic light). One 3600 s episode = 720 env steps = 11,520 timesteps.

Loading a model elsewhere (e.g. for XAI): `PPO.load("member3/models/ppo_4x4_300000_s1.zip", device="cpu")`;
input = one agent's observation (11 numbers), output = action 0 or 1 (which green phase to select).

## Agent definition

- **Agent:** one per traffic light (16), all sharing one policy.
- **State (11):** current green phase (one-hot), min-green flag, density and queue per incoming lane (default `sumo-rl`).
- **Action (2):** next green phase.
- **Reward:** default `sumo-rl` reward (change in accumulated waiting time).
- **Algorithm:** PPO, `MlpPolicy`, lr 3e-4, gamma 0.99, `n_steps=128`, `batch_size=256`, CPU.

## Results (mean of evaluation seeds 100-102; lower is better for waiting / queue / backlog)

Models are named `<timesteps>_s<training seed>`; `_multi` = trained on 3 demand files in turn.
`ppo_4x4_300000.zip` (no suffix) is the first run, training seed 42; its evaluation on the training demand is `outputs/eval_summary_ppo.csv`.
Each training run is one model; numbers below are per model.

**Training demand (x1.0)**

| Model | Avg waiting | Avg queue | Throughput |
|---|---|---|---|
| 300k, seeds 42 / 1 / 2 | 0.403 / 0.401 / 0.399 | 20.9 / 20.8 / 20.8 | 9384 / 9384 / 9389 |
| 600k single, seeds 1 / 2 | 0.457 / 0.462 | 21.8 / 22.3 | 9383 / 9388 |
| 600k multi, seeds 1 / 2 | 0.602 / 0.459 | 24.3 / 22.3 | 9389 / 9392 |

**Other demand files (avg waiting)**

| Model | c1 | c2 |
|---|---|---|
| 300k single (c2: seeds 42 / 1 / 2) | 0.827 (seed 1) | 0.895 / 1.046 / 0.968 |
| 600k single, seeds 1 / 2 | 0.981 / 0.861 | 2.154 / 1.185 |
| 600k multi, seeds 1 / 2 | 0.921 / 0.912 | 0.641 / 0.506 |

Note: the multi models were trained on c1 and c2, so these two columns are not unseen demand for them.

**Higher traffic, never trained on (x1.2 vehicles)**

| Model | Avg queue | Throughput | Vehicles still waiting to enter at the end |
|---|---|---|---|
| 300k single, seeds 1 / 2 | 138.5 / 144.4 | 10293 / 10211 | 723 / 669 |
| 600k multi, seeds 1 / 2 | 93.1 / 123.1 | 11051 / 10553 | 0.3 / 464 |

Lower traffic (x0.8, seed 1 only): single 0.255 waiting / 10.1 queue, multi 0.458 / 13.7. No vehicles left waiting.

## Summary and limits

- Training converges in about 150-270k timesteps and then stays flat (see `learning_curves.png`, `convergence_summary.csv`).
- Single-pattern training is best on the training demand and stable across 3 training seeds (waiting about 0.40).
- Multi-demand training is clearly better on c2 and holds up better at x1.2 traffic in both seeds (smaller queue, higher throughput, fewer vehicles left waiting), at the cost of a somewhat higher waiting time on the training demand.
- Waiting time alone is misleading when the network is overloaded (vehicles that cannot enter are not counted), so compare it together with queue, throughput and backlog.
- Only 2-3 training seeds per setting; differences between seeds are sometimes large (e.g. single 600k on c2: 1.19 vs 2.15; multi at x1.2: 0 vs 464 vehicles left waiting).
- The reward used for training (waiting-time change) is not identical to the evaluation metrics, so a higher reward does not always mean a lower average waiting time.
- `4x4c1c2.rou.xml` and `4x4c2c1.rou.xml` give the same demand as `4x4c1c2c1c2` and `4x4c2` for a 3600 s episode (route files are split into 20,000 s blocks), so they are not extra test patterns.
