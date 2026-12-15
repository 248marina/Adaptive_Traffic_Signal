# 4. Evaluation and comparison

This section compares the two techniques the project set out to compare, tabular Q-learning
(member 2) and PPO with a shared policy over the 16 traffic lights (member 3), on the same
settings, against each other and against non-learned baselines. Every number below is
reproduced by `member4/build_comparison.py` from the result files in `member2/outputs/` and
`member3/outputs/`, and `member4/verify_outputs.py` re-checks each one against those files.

## 4.1 What is compared, and on what settings

**Controllers.** Six baselines from member 2's evaluation: the network's default fixed-time
program, four cyclic plans that switch phase every 5, 10, 15 or 30 simulated seconds, and a
random controller. Two learned controllers: one Q-table (member 2) and seven PPO models
(member 3): three trained for 300k timesteps on the training demand (training seeds 42, 1, 2),
two trained for 600k on the training demand (seeds 1, 2), and two trained for 600k on three
demand files in turn (the "multi-demand" models, seeds 1, 2).

**Settings.** Both members build the environment with the same parameters, which we checked
by reading `member2/common.py` and `member3/eval_ppo.py`: network `4x4.net.xml`, route
`4x4c1c2c1c2.rou.xml` (9600 vehicles per 3600 s episode, counted from the flow definitions),
`num_seconds=3600`, `min_green=5`, `delta_time=5`, and the same evaluation seeds 100, 101, 102
passed as the SUMO seed. The only differences are cosmetic: member 2 passes
`sumo_warnings=False` and `--no-step-log true`, which change logging, not traffic. Member 3
passes `--scale` only for the x0.8 and x1.2 runs.

Because the evaluation seed fixes the demand realisation, runs with the same seed are paired.
That is the basis of the significance tests in 4.5.

**Metrics** (from `sumo_rl/environment/env.py`, identical for both members):

| Metric | Meaning | Better |
|---|---|---|
| `mean_waiting` | mean over the vehicles currently in the network of SUMO's `getWaitingTime`: the consecutive time the vehicle has been standing (speed below 0.1 m/s, voluntary stops excluded). It resets when the vehicle moves, so it is the current stop time, not the accumulated delay over the trip | lower |
| `mean_queue` | mean number of halting vehicles per step (speed < 0.1 m/s) | lower |
| `mean_speed` | mean vehicle speed (m/s) | higher |
| `throughput` | vehicles that arrived by the end of the episode | higher |
| `final_backlogged` | vehicles that never managed to enter the network | lower |

Because it resets, `mean_waiting` is a current stop time rather than a trip delay: it cannot be compared with a queueing-theory average delay, and it stays small in absolute terms even when about 20 vehicles are halted. The metric comes from `sumo_rl/environment/env.py` line 428, which calls `traci.vehicle.getWaitingTime`.
`mean_waiting` only counts vehicles that are already inside the network. A controller that
keeps vehicles from entering can therefore look good on waiting time; this is why the tables
always carry throughput and `final_backlogged` next to it, and why section 4.6 turns on it.

## 4.2 Where the numbers come from

`member2/README_member2.md` states that the SUMO executable was blocked by a Windows
Application Control policy and that "no real simulation or result table is available". That
note is out of date for the files that are in the repository. The checks below are what the
comparison rests on:

| Check | Result |
|---|---|
| `member2/outputs/eval_summary.csv` recomputed from `eval_timeseries.csv` | 21 runs, 720 steps each, maximum difference 1e-14 s on waiting time and 0 on queue length |
| `decision_log.csv` holds every per-agent decision | 34,560 rows = 720 steps x 16 signals x 3 seeds |
| `training_log.csv` holds the 40 training episodes behind the Q-table | epsilon 0.899 -> 0.014, mean waiting 2.58 -> 0.50 s |
| The Q-table covers the states it was evaluated on | 1.2% of the 34,560 decisions fell back to the round-robin rule, so the evaluated policy is the learned one |
| `member3` eval files: seeds and wall time | 25 files, each with seeds 100/101/102 and a positive evaluation wall time of 6-23 s per episode |
| Every evaluated PPO model exists in `member3/models/` | 7 models, none missing |

A hand-written summary cannot reproduce a 720-step time series to 1e-14, so member 2's
evaluation tables are the output of real episodes. Member 3's files record the evaluation
wall time of each episode and every one of them has the model it names on disk. One file,
`eval_ppo_4x4_600000_s1_multi.csv`, records route `4x4c1c2` while its file name carries no
route suffix; `4x4c1c2.rou.xml` releases the same 9600 vehicles as `4x4c1c2c1c2.rou.xml`
inside 3600 s (`check_route_files.py`), so it is counted as the training demand.

What these checks cannot establish is that no file was ever edited by hand. They show that
the files are mutually consistent and consistent with the models on disk. Member 2 should
update that paragraph of `README_member2.md`, because as written it invites the reader to
assume the numbers are placeholders.

## 4.3 The training demand

Both techniques were trained on this demand, so this is the fairest comparison. Values are
mean ± sample standard deviation over the runs of that row.

Two cautions on reading the ± column and the ranking. (1) For fixed-time, the cyclic plans and
Q-learning the runs are the three evaluation seeds of one controller, so the spread is evaluation noise only.
For the PPO rows the runs are models x evaluation seeds (3 x 3 = 9, or 2 x 3 = 6), so the spread also contains
the difference between training seeds; the significance tests in 4.5 avoid this by averaging the models of a
family per evaluation seed. (2) "PPO 300k" is the best of the three PPO families on the same evaluation
seeds (100-102) used for the comparison. The choice of the best family and its evaluation share the seeds,
so its lead over the 600k families is slightly optimistic; the lead of PPO over Q-learning does not depend on
that choice, since every PPO family has lower queue length and higher speed than the Q-table.

| method | models | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| fixed-time (default program) | 1 | 3 | 6.906 ± 0.018 | 124.6 ± 0.5 | 6.22 ± 0.02 | 9290 ± 5 | 0.0 |
| random | 1 | 3 | 2.810 ± 0.254 | 139.3 ± 13.5 | 4.81 ± 0.25 | 9132 ± 49 | 16.0 |
| cyclic 30 s | 1 | 3 | 3.971 ± 0.013 | 96.9 ± 0.3 | 6.86 ± 0.01 | 9307 ± 6 | 0.0 |
| cyclic 15 s | 1 | 3 | 1.547 ± 0.006 | 86.5 ± 0.2 | 6.42 ± 0.00 | 9284 ± 5 | 0.0 |
| cyclic 10 s | 1 | 3 | 0.426 ± 0.010 | 34.7 ± 0.7 | 7.65 ± 0.03 | 9334 ± 2 | 0.0 |
| cyclic 5 s | 1 | 3 | 0.427 ± 0.006 | 34.8 ± 0.6 | 7.64 ± 0.03 | 9336 ± 2 | 0.0 |
| Q-learning | 1 | 3 | 0.520 ± 0.021 | 32.8 ± 1.6 | 8.37 ± 0.11 | 9362 ± 9 | 0.0 |
| PPO 600k, multi-demand | 2 | 6 | 0.531 ± 0.078 | 23.3 ± 1.2 | 9.37 ± 0.07 | 9390 ± 13 | 0.0 |
| PPO 600k, single-demand | 2 | 6 | 0.459 ± 0.015 | 22.1 ± 0.6 | 9.43 ± 0.05 | 9386 ± 6 | 0.0 |
| PPO 300k, single-demand | 3 | 9 | **0.401 ± 0.017** | **20.9 ± 1.0** | **9.50 ± 0.06** | 9386 ± 10 | 0.0 |

![Training demand](outputs/fig1_train_demand.png)

Three things stand out.

1. **PPO is best on every metric that separates the controllers.** The best PPO family has the
   lowest waiting time (0.40 s), the lowest halting count (20.9 vehicles) and the highest speed
   (9.50 m/s); the two PPO families also hold the two highest throughputs (9386 and 9390).
2. **The gap to the best cyclic plan is much smaller than the gap to the default program.** A
   plan that simply alternates the phases every 10 s already reaches 0.43 s of waiting and
   34.7 halting vehicles. The distance from the default program (6.91 s, 124.6 halting) to
   that plan is about 16x; the distance from that plan to PPO is 6% on waiting and 40% on
   queue length.
3. **Q-learning lands between the cyclic plans and PPO.** Its waiting time (0.52 s) is worse
   than a 10 s cycle, while its queue length (32.8) and speed (8.37 m/s) are better. Its
   policy is not a disguised round-robin: 98.8% of its decisions came from the learned table.

Training effort is roughly comparable, which matters for reading the ranking: Q-learning ran
40 episodes of 720 steps x 16 signals (about 461k agent-steps); the 300k PPO models ran 300k
agent-steps and the 600k models 600k. Member 2 does not record the training wall time, so the
comparison cannot be extended to compute cost.

## 4.4 Change against the fixed-time program

Percentage change of each method's mean against the default fixed-time program on the
training demand (negative is better for waiting, halting and backlog):

| method | waiting | halting | speed | throughput | waiting vs best cyclic |
|---|---|---|---|---|---|
| fixed-time (default program) | +0.0% | +0.0% | +0.0% | +0.0% | +1521% |
| random | -59.3% | +11.8% | -22.7% | -1.7% | +560% |
| cyclic 30 s | -42.5% | -22.2% | +10.2% | +0.2% | +832% |
| cyclic 15 s | -77.6% | -30.6% | +3.2% | -0.1% | +263% |
| cyclic 10 s | -93.8% | -72.1% | +23.0% | +0.5% | +0.0% |
| cyclic 5 s | -93.8% | -72.1% | +22.9% | +0.5% | +0.2% |
| Q-learning | -92.5% | -73.7% | +34.6% | +0.8% | +22.1% |
| PPO 600k, multi-demand | -92.3% | -81.3% | +50.7% | +1.1% | +24.6% |
| PPO 600k, single-demand | -93.3% | -82.3% | +51.7% | +1.0% | +7.8% |
| PPO 300k, single-demand | -94.2% | -83.3% | +52.8% | +1.0% | -5.8% |

The "-94%" headline is real but it is mostly a statement about the baseline. The default
program in this network is a long multi-phase plan that wastes green time; every controller
that can shorten a cycle beats it by an order of magnitude, including a plan with no
learning at all. The informative column is the last one: against the best non-learned plan,
PPO gains 5.8% on waiting, 40% on halting vehicles and 25% on speed, while Q-learning *loses*
22% on waiting and gains on queue length and speed. A report that quotes only the improvement
over the default program would overstate what the learning adds.

## 4.5 Are the differences real?

Paired t-test on the three evaluation seeds, training demand. With three pairs the test has
two degrees of freedom: the interval is wide, and only a large, consistent difference can be
called established.

| contrast (A vs B) | metric | mean A vs B | diff | t | p | Cohen dz | 95% CI of diff |
|---|---|---|---|---|---|---|---|
| Q-learning vs fixed-time | waiting | 0.520 vs 6.906 | -6.386 | -314.45 | <0.0001 | -181.6 | [-6.473, -6.298] |
| Q-learning vs cyclic 10 s | waiting | 0.520 vs 0.426 | +0.094 | 6.78 | 0.021 | 3.92 | [+0.035, +0.154] |
| Q-learning vs cyclic 10 s | halting | 32.8 vs 34.7 | -1.930 | -1.72 | 0.228 | -0.99 | [-6.766, +2.905] |
| Q-learning vs cyclic 10 s | throughput | 9362 vs 9334 | +27.7 | 4.99 | 0.038 | 2.88 | [+3.8, +51.5] |
| PPO 300k vs fixed-time | waiting | 0.401 vs 6.906 | -6.505 | -506.72 | <0.0001 | -292.6 | [-6.560, -6.450] |
| PPO 300k vs cyclic 10 s | waiting | 0.401 vs 0.426 | -0.025 | -1.93 | 0.194 | -1.11 | [-0.081, +0.031] |
| PPO 300k vs cyclic 10 s | halting | 20.9 vs 34.7 | -13.838 | -16.13 | 0.0038 | -9.31 | [-17.530, -10.147] |
| PPO 300k vs cyclic 10 s | throughput | 9386 vs 9334 | +51.7 | 8.09 | 0.0149 | 4.67 | [+24.2, +79.1] |
| PPO 300k vs Q-learning | waiting | 0.401 vs 0.520 | -0.119 | -14.33 | 0.0048 | -8.28 | [-0.155, -0.083] |
| PPO 300k vs Q-learning | halting | 20.9 vs 32.8 | -11.908 | -18.32 | 0.0030 | -10.58 | [-14.706, -9.111] |
| PPO 300k vs Q-learning | throughput | 9386 vs 9362 | +24.0 | 3.84 | 0.062 | 2.22 | [-2.9, +50.9] |
| PPO 300k vs PPO 600k single | waiting | 0.401 vs 0.459 | -0.058 | -6.28 | 0.024 | -3.63 | [-0.098, -0.018] |
| PPO 300k vs PPO 600k multi | waiting | 0.401 vs 0.531 | -0.130 | -13.41 | 0.0055 | -7.74 | [-0.171, -0.088] |

![Paired differences](outputs/fig4_paired_diffs.png)

What is established on this data:

- Both learned controllers beat the default program by a margin far larger than the seed
  noise.
- **PPO beats Q-learning on waiting time (23% lower, p = 0.005) and on queue length (36%
  lower, p = 0.003).** The throughput difference (0.26%) is not established (p = 0.062).
- **PPO's queue-length advantage over the best cyclic plan is established (40% lower,
  p = 0.004), and so is its throughput advantage (0.55%, p = 0.015). Its waiting-time
  advantage (5.8%) is not (p = 0.19, interval from -7.5% to +2.9%).**
- **Q-learning is significantly worse than a 10 s cyclic plan on waiting time (+22%,
  p = 0.021).** Its advantages in queue length and speed over that plan are not established
  (p = 0.23 for queue length).
- Training PPO longer did not help on this demand: 300k beats both 600k families on waiting
  time (p = 0.024 and p = 0.0055). This matches member 3's own convergence summary, where the
  learning curve is flat after 150-270k timesteps.

What is not established: anything about throughput differences between PPO and Q-learning,
and the direction of the Q-learning versus cyclic comparison on queue length. Three seeds
cannot settle a 2-vehicle difference in a mean of 33.

A non-parametric test is not a way out: with three pairs, an exact Wilcoxon signed-rank test
cannot return a p-value below 0.25. More evaluation seeds, not a different test, is what would
tighten these statements.

## 4.6 Other demand patterns

Both members evaluated on two other demand files. The baselines and Q-learning have one
evaluation seed there (member 2's `GEN_SEED = 100`), the PPO models have three.

| scenario | method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| 4x4c1 | fixed-time | 1 | 1 | 6.969 | 134.7 | 9743 | 0 |
| 4x4c1 | cyclic 10 s | 1 | 1 | 0.787 | 107.6 | 9526 | 32 |
| 4x4c1 | cyclic 30 s | 1 | 1 | 4.170 | 109.4 | 9763 | 0 |
| 4x4c1 | Q-learning | 1 | 1 | 0.830 | 91.7 | 9610 | 45 |
| 4x4c1 | PPO 300k, single | 1 | 3 | 0.827 ± 0.058 | 43.5 ± 4.0 | 9808 | 0 |
| 4x4c1 | PPO 600k, single | 2 | 6 | 0.921 ± 0.070 | 35.5 ± 1.1 | 9829 | 0 |
| 4x4c1 | PPO 600k, multi | 2 | 6 | 0.917 ± 0.017 | 39.9 ± 3.2 | 9823 | 0 |
| 4x4c2 | fixed-time | 1 | 1 | 8.076 | 163.9 | 8780 | 463 |
| 4x4c2 | cyclic 10 s | 1 | 1 | 0.652 | 66.5 | 7133 | 2101 |
| 4x4c2 | cyclic 30 s | 1 | 1 | 4.884 | 144.1 | 8744 | 504 |
| 4x4c2 | Q-learning | 1 | 1 | 0.575 | 45.5 | 7569 | 1755 |
| 4x4c2 | PPO 300k, single | 3 | 9 | 0.970 ± 0.072 | 24.0 ± 0.9 | 9395 | 0 |
| 4x4c2 | PPO 600k, single | 2 | 6 | 1.670 ± 0.532 | 29.6 ± 4.9 | 9387 | 0 |
| 4x4c2 | PPO 600k, multi | 2 | 6 | 0.574 ± 0.075 | 22.2 ± 0.6 | 9386 | 0 |

![Other demand patterns](outputs/fig2_scenarios.png)

**4x4c1** (stochastic demand, `probability="0.35"` flows). Waiting times are almost equal
across the learned controllers (0.83 for both Q-learning and PPO 300k), but the queue lengths
are not: 92 halting vehicles for Q-learning against 43 for PPO, and Q-learning leaves 45
vehicles outside while PPO leaves none. Because the demand here is random rather than
scheduled, two controllers do not see exactly the same vehicles, so this scenario is the
weakest of the three for a paired reading.

**4x4c2.** This is where the ranking breaks. The two controllers with the most vehicles stuck
outside the network, cyclic 10 s (2101) and Q-learning (1755), still post the third and second
lowest waiting times, because a vehicle that never enters is never counted. Their throughput
is 7133 and 7569 out of 9600, against 9395 for PPO. The multi-demand PPO models, which were
trained on this file, are the best here (0.574 s, 22.2 halting, nothing left outside); that
advantage is not evidence of generalisation, since this is training data for them.

![Rank by metric](outputs/fig3_rank_matrix.png)

The rank matrix is the honest summary of this section: on the training demand the metrics
mostly agree, and on 4x4c2 they do not. A comparison that reports only waiting time would
rank Q-learning second on 4x4c2, ahead of every PPO model except one, while it silently drops
1755 of 9600 vehicles out of the measurement.

## 4.7 Demand level

Only member 3 ran the off-training traffic levels, so this section ranks PPO variants and
nothing else.

| traffic level | PPO family | models | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|
| x0.8 | PPO 300k, single | 1 | 0.255 ± 0.018 | 10.1 ± 0.7 | 7523 | 0 |
| x0.8 | PPO 600k, multi | 1 | 0.458 ± 0.005 | 13.7 ± 0.3 | 7526 | 0 |
| x1.2 | PPO 300k, single | 2 | 1.467 ± 0.125 | 141.5 ± 13.7 | 10252 | 696 |
| x1.2 | PPO 600k, multi | 2 | 1.295 ± 0.020 | 108.1 ± 16.8 | 10802 | 232 |

![Demand level](outputs/fig5_demand_scale.png)

The grid is still fluid at x1.0 (queue about 21 vehicles, nothing left outside) and saturated
at x1.2 (queue above 100, and the single-demand models leave 696 vehicles outside on average,
against 232 for the multi-demand models).
The multi-demand models hold up better at x1.2 in both seeds, which is the one place in this
comparison where training on more than one demand pattern shows a clear benefit.

There is no fixed-time, cyclic or Q-learning run at x0.8 or x1.2, so this section cannot say
whether the learned controllers beat a 10 s cycle under heavier traffic. Given that a 10 s
cycle matches PPO on waiting time at x1.0, that is the single most important missing
comparison.

## 4.8 Convergence

![Convergence](outputs/fig6_convergence.png)

Rewards cannot be overlaid: Q-learning logs the sum of rewards per episode and PPO the mean reward per
step. The two curves therefore share an x axis (agent-steps, one decision of one traffic light; one
episode is 720 x 16 = 11,520) and a y quantity that is comparable: the share of the total improvement
already reached, using the rule of `member3/plot_learning.py` (first point at 90% of the way from the
start to the mean of the last 10 points). For Q-learning the measured quantity is the (negated) mean
waiting time of each training episode, for PPO the mean episode reward. `convergence.csv` has the numbers.

| run | quantity | agent-steps in total | agent-steps to 90% of improvement |
|---|---|---|---|
| Q-learning | -mean waiting per episode | 460,800 | 195,840 |
| PPO 300k, seed 1 | ep_rew_mean | 301,056 | 151,552 |
| PPO 300k, seed 2 | ep_rew_mean | 301,056 | 208,896 |
| PPO 600k, seed 1 | ep_rew_mean | 600,064 | 266,240 |
| PPO 600k, seed 2 | ep_rew_mean | 600,064 | 219,136 |

Both techniques reach 90% of their improvement after roughly 150k-270k agent-steps; the sample
efficiency is similar. The four PPO numbers above are also exactly the ones in `member3/outputs/convergence_summary.csv`, which member 3 computed independently with `plot_learning.py`, so the agreement is a cross-check rather than a coincidence. Two reasons not to read more into it: the Q-learning episodes still include
epsilon-greedy exploration (epsilon is 0.014 only at the end), and the Q-learning curve is one run, so
its dip around 200k agent-steps cannot be separated from training noise. The multi-demand PPO runs are
left out because their demand changes every chunk. Where the curves differ is the ceiling, not the speed:
the evaluation in 4.3 shows that PPO ends with a lower queue.

## 4.9 Compute cost

| technique | model | training agent-steps | training time (s) | evaluation time per episode (s) |
|---|---|---|---|---|
| Q-learning | `q_tables.pkl` | 460,800 | not recorded | not recorded |
| PPO | `ppo_4x4_300000` | 300,000 | 543 | not recorded |
| PPO | `ppo_4x4_300000_s1` | 300,000 | 497 | 8.6 |
| PPO | `ppo_4x4_300000_s2` | 300,000 | 564 | 7.5 |
| PPO | `ppo_4x4_600000_s1` | 600,064 | 872 | 9.2 |
| PPO | `ppo_4x4_600000_s2` | 600,064 | 1405 | 9.3 |
| PPO | `ppo_4x4_600000_s1_multi` | 614,400 | 963 | 8.5 |
| PPO | `ppo_4x4_600000_s2_multi` | 614,400 | 938 | 10.6 |

Source: `member3/outputs/training_time.txt` and the `eval_time_s` column of member 3's evaluation files
(`compute_cost.csv`). The PPO times are wall-clock times on the author's machine, and the 600k seed 2
run took 1.6x as long as seed 1 for the same number of steps, so differences of this size are machine
load, not algorithm. The evaluation time is per episode, meaning 3600 s of simulated traffic. Q-learning's wall time was never logged, so the **time** comparison between the two
techniques is open; what can be compared is the number of agent-steps, and there Q-learning (460,800) sits
between the 300k and 600k PPO models.

## 4.10 Where the comparison is thin

| Gap | Why it matters | What would close it |
|---|---|---|
| 3 evaluation seeds | Only large differences can be established; the waiting-time gap between PPO and the 10 s cycle is not | Re-run `member2/evaluate.py` and `member3/eval_ppo.py` with seeds 100-109 |
| One Q-table, no training-seed spread | Q-learning's spread is evaluation noise only; PPO has 3 training seeds | Retrain the Q-table with 2-3 different exploration seeds and evaluate each |
| Baselines have one seed on 4x4c1 / 4x4c2 | No paired test is possible off the training demand | Set `EVAL_SEEDS = [100, 101, 102]` and `GEN_SEED` per seed in `member2/config.py`, rerun `evaluate.py` |
| No baselines at x0.8 / x1.2 | The demand-level section ranks PPO variants only | Add a `--scale` argument to `member2/evaluate.py` (mirroring `member3/eval_ppo.py`) and rerun the baselines |
| Q-learning's training and evaluation wall time are not recorded | The time comparison in 4.9 has no Q-learning row | Add a timer to `member2/train_qlearning.py` and `member2/evaluate.py`, like `member3/outputs/training_time.txt`, then rerun `convergence_and_cost.py` |
| 4x4c1 demand is stochastic | Two controllers do not see the same vehicles | Treat 4x4c1 numbers as indicative; rely on the deterministic scenarios for paired claims |
| `README_member2.md` says the results do not exist | A reader will not trust the tables | Update that paragraph (section 4.2) |
| The `random` baseline does not reproduce | Its actions come from an unseeded action-space sampler, so a rerun of `member2/evaluate.py` lands on a different waiting time for that row only (2.45-2.65 s on the three seeds against the 2.64-3.10 s in the file). No conclusion depends on it: `random` is worse than every cyclic plan and every learned controller | Seed the action space (`env.action_spaces(ts).seed(seed)`) in `member2/evaluate.py` and rerun that one method |

## 4.11 Conclusions for the report

- On the training demand, **PPO is the best controller on every metric**: 0.40 s average
  waiting, 20.9 halting vehicles, 9.50 m/s, 9386 vehicles arrived, none left outside. It beats
  Q-learning on waiting time (23% lower) and queue length (36% lower), both significant at
  n = 3.
- **Most of the improvement over the "fixed-time baseline" comes from the baseline itself.**
  A hand-written 10 s cyclic plan already achieves -94% waiting and -72% halting vehicles
  against the network's default program. The learned controllers' advantage has to be stated
  against that plan, not against the default program.
- **PPO's advantage over the best cyclic plan is established for queue length (-40%) and
  throughput (+0.55%), not for average waiting time (-5.8%, p = 0.19).** The report should
  say so.
- **Q-learning does not beat a tuned cyclic plan on delay** (+22% waiting, p = 0.021); it does
  improve queue length and speed, but with three seeds that improvement is not established.
- **The ranking is demand-dependent.** On 4x4c2 the short-cycle and Q-learning policies look
  good on waiting time only because they leave 1755-2101 of 9600 vehicles outside the network.
  Any comparison in the report must report throughput and backlog next to waiting time.
- **Convergence is similar; the difference is the ceiling.** Q-learning and PPO both reach 90% of their improvement after about 150k-270k agent-steps (4.8). The time cost cannot be compared yet because Q-learning's wall time was not recorded (4.9).
- **Longer PPO training did not help** on the training demand, and the multi-demand models
  pay for their robustness with a worse result on the training demand (0.531 vs 0.401 s) while
  being the best at x1.2 traffic.

## Appendix: per-model means on the training demand

| model | method | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput |
|---|---|---|---|---|---|---|
| `ppo_4x4_300000` | PPO 300k, single | 3 | 0.403 ± 0.002 | 20.9 ± 0.2 | 9.50 ± 0.01 | 9384 |
| `ppo_4x4_300000_s1` | PPO 300k, single | 3 | 0.401 ± 0.009 | 20.8 ± 0.6 | 9.51 ± 0.04 | 9384 |
| `ppo_4x4_300000_s2` | PPO 300k, single | 3 | 0.399 ± 0.033 | 20.8 ± 1.8 | 9.50 ± 0.11 | 9389 |
| `ppo_4x4_600000_s1` | PPO 600k, single | 3 | 0.457 ± 0.015 | 21.8 ± 0.5 | 9.46 ± 0.05 | 9383 |
| `ppo_4x4_600000_s2` | PPO 600k, single | 3 | 0.462 ± 0.018 | 22.3 ± 0.7 | 9.41 ± 0.05 | 9388 |
| `ppo_4x4_600000_s1_multi` | PPO 600k, multi | 3 | 0.602 ± 0.006 | 24.3 ± 0.6 | 9.37 ± 0.10 | 9389 |
| `ppo_4x4_600000_s2_multi` | PPO 600k, multi | 3 | 0.459 ± 0.006 | 22.3 ± 0.4 | 9.37 ± 0.04 | 9392 |

Q-learning is a single Q-table: its three rows in the tables above are the three evaluation
seeds, not three training runs. The spread across PPO training seeds is small on the training
demand (0.399-0.403 for the 300k models) and larger on 4x4c2 (0.895-1.046), which is a reason
to prefer the training-demand comparisons and to treat single-seed scenarios as indicative.
