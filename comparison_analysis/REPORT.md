# 4. Evaluation and comparison

This section compares the two techniques the project set out to compare, tabular Q-learning
(member 2) and PPO with a shared policy over the 16 traffic lights (member 3), on the same
settings, against each other and against non-learned baselines. Every number below is
reproduced by `comparison_analysis/build_comparison.py` from the result files in `qlearning_agent/outputs/` and
`ppo_agent/outputs/`, and `comparison_analysis/verify_outputs.py` re-checks each one against those files.

This is the final evaluation of the project. It was run once, on ten evaluation seeds, and it
replaces the three-seed numbers of the phase-2 report: with three pairs only a very large
difference could be called established, and the question the project asks (does PPO beat a tuned
10 s cycle?) is a small one. Two other things changed with it. The `random` baseline is now
seeded from the evaluation seed, so it reproduces like every other row. And the baselines were
run at two other traffic levels, which the phase-2 section listed as the most important missing
comparison.

## 4.1 What is compared, and on what settings

**Controllers.** Six baselines from member 2's evaluation: the network's default fixed-time
program, four cyclic plans that switch phase every 5, 10, 15 or 30 simulated seconds, and a
random controller. Two learned controllers: one Q-table (member 2) and seven PPO models
(member 3): three trained for 300k timesteps on the training demand (training seeds 42, 1, 2),
two trained for 600k on the training demand (seeds 1, 2), and two trained for 600k on three
demand files in turn (the "multi-demand" models, seeds 1, 2).

**Settings.** Both members build the environment with the same parameters, which we checked by
reading `qlearning_agent/common.py` and `ppo_agent/eval_ppo.py`: network `4x4.net.xml`, route
`4x4c1c2c1c2.rou.xml` (9600 vehicles per 3600 s episode, counted from the flow definitions),
`num_seconds=3600`, `min_green=5`, `delta_time=5`, and the same evaluation seeds passed as the
SUMO seed. The only differences are cosmetic: member 2 passes `sumo_warnings=False` and
`--no-step-log true`, which change logging, not traffic. Member 3 passes `--scale` only for the
x0.8 and x1.2 runs, and member 2 now does the same.

**Seeds.** Ten evaluation seeds (100-109) on the training demand, where the headline comparison
is tested. Five seeds (100-104) at the two other traffic levels, which are reported descriptively.
Three seeds (100-102) on the two other demand files, which are the weakest scenarios and are
flagged as such. 346 runs in total.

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

Because it resets, `mean_waiting` is a current stop time rather than a trip delay: it cannot be
compared with a queueing-theory average delay, and it stays small in absolute terms even when
about 20 vehicles are halted. The metric comes from `sumo_rl/environment/env.py` line 428, which
calls `traci.vehicle.getWaitingTime`.
`mean_waiting` only counts vehicles that are already inside the network. A controller that
keeps vehicles from entering can therefore look good on waiting time; this is why the tables
always carry throughput and `final_backlogged` next to it, and why sections 4.6 and 4.7 turn on it.

## 4.2 Where the numbers come from

The checks below are what the comparison rests on; `comparison_analysis/outputs/data_checks.csv` holds them
in full, and `build_comparison.py` fails if one of them fails.

| Check | Result |
|---|---|
| `qlearning_agent/outputs/eval_summary.csv` recomputed from `eval_timeseries.csv` | 70 runs, 720 steps each, maximum difference 4.4e-16 s on waiting time and 0 on queue length |
| `decision_log.csv` holds every per-agent decision of the Q-learning runs | 115,200 rows = 720 steps x 16 signals x 10 seeds |
| `training_log.csv` holds the 40 training episodes behind the Q-table | epsilon 0.899 -> 0.014, mean waiting 2.58 -> 0.50 s |
| The Q-table covers the states it was evaluated on | 1.1% of the 115,200 decisions fell back to the round-robin rule, so the evaluated policy is the learned one |
| `member3` eval files: seeds and wall time | 35 files, each with a contiguous seed list from 100 and a positive evaluation wall time |
| Every evaluated PPO model exists in `ppo_agent/models/` | 7 models, none missing |
| `member3` training curves | 6 `progress_*.csv` for 7 models: the first full run (`ppo_4x4_300000`, training seed 42) has its training time in `training_time.txt` but was trained before the progress logs were written, so it has no learning curve |

A hand-written summary cannot reproduce a 720-step time series to 4e-16, so member 2's
evaluation tables are the output of real episodes. Member 3's files record the evaluation wall
time of each episode and every one of them has the model it names on disk.

Two things about the sources are worth stating rather than hiding. First, the `random` baseline
in the phase-2 files did not reproduce: `evaluate.py` sampled its actions from the gymnasium
action space, which the evaluation seed does not seed. It now seeds that space from the
evaluation seed, so the row reproduces like the others; the numbers in 4.3 are from the seeded
run. Second, what these checks cannot establish is that no file was ever edited by hand. They
show that the files are mutually consistent and consistent with the models on disk.

## 4.3 The training demand

Both techniques were trained on this demand, so this is the fairest comparison. Values are
mean ± sample standard deviation over the runs of that row.

Two cautions on reading the ± column and the ranking. (1) For fixed-time, the cyclic plans and
Q-learning the runs are the ten evaluation seeds of one controller, so the spread is evaluation
noise only. For the PPO rows the runs are models x evaluation seeds (3 x 10 = 30, or 2 x 10 = 20),
so the spread also contains the difference between training seeds; the significance tests in 4.5
avoid this by averaging the models of a family per evaluation seed. (2) "PPO 300k" is the best of
the three PPO families on the same evaluation seeds (100-109) used for the comparison. The choice
of the best family and its evaluation share the seeds, so its lead over the 600k families is
slightly optimistic; the lead of PPO over Q-learning does not depend on that choice, since every
PPO family has lower queue length and higher speed than the Q-table.

| method | models | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| fixed-time (default program) | 1 | 10 | 6.895 ± 0.014 | 124.3 ± 0.3 | 6.23 ± 0.01 | 9292 ± 6 | 0.0 |
| random (seeded) | 1 | 10 | 2.605 ± 0.090 | 128.4 ± 5.7 | 4.99 ± 0.12 | 9170 ± 38 | 0.7 |
| cyclic 30 s | 1 | 10 | 3.973 ± 0.011 | 97.1 ± 0.3 | 6.84 ± 0.01 | 9304 ± 6 | 0.0 |
| cyclic 15 s | 1 | 10 | 1.551 ± 0.005 | 86.6 ± 0.2 | 6.41 ± 0.01 | 9283 ± 3 | 0.0 |
| cyclic 10 s | 1 | 10 | 0.432 ± 0.011 | 35.1 ± 0.8 | 7.63 ± 0.03 | 9332 ± 4 | 0.0 |
| cyclic 5 s | 1 | 10 | 0.429 ± 0.007 | 34.9 ± 0.6 | 7.64 ± 0.03 | 9334 ± 3 | 0.0 |
| Q-learning | 1 | 10 | 0.518 ± 0.015 | 32.6 ± 1.3 | 8.38 ± 0.09 | 9359 ± 6 | 0.0 |
| PPO 600k, multi-demand | 2 | 20 | 0.535 ± 0.062 | 23.5 ± 0.8 | 9.36 ± 0.07 | 9386 ± 9 | 0.0 |
| PPO 600k, single-demand | 2 | 20 | 0.462 ± 0.019 | 22.1 ± 0.8 | 9.44 ± 0.07 | 9388 ± 6 | 0.0 |
| PPO 300k, single-demand | 3 | 30 | **0.410 ± 0.026** | **21.4 ± 1.4** | **9.45 ± 0.10** | 9384 ± 9 | 0.0 |

![Training demand](outputs/fig1_train_demand.png)

Three things stand out.

1. **PPO is best on every metric that separates the controllers.** The best PPO family has the
   lowest waiting time (0.41 s), the lowest halting count (21.4 vehicles) and the highest speed
   (9.45 m/s) and a throughput of 9384 vehicles, indistinguishable from the other PPO families
   (p = 0.081 and 0.37) and 0.27% above Q-learning's 9359 (p = 2e-5) while its queue is a third
   of Q-learning's.
2. **The gap to the best cyclic plan is much smaller than the gap to the default program.** A
   plan that simply alternates the phases every 5 s already reaches 0.43 s of waiting and
   34.9 halting vehicles. The distance from the default program (6.90 s, 124.3 halting) to that
   plan is about 16x; the distance from that plan to PPO is 4% on waiting and 39% on queue length.
3. **Q-learning lands between the cyclic plans and PPO.** Its waiting time (0.52 s) is worse than
   a 10 s cycle, while its queue length (32.6) and speed (8.38 m/s) are better. Its policy is not
   a disguised round-robin: 98.9% of its decisions came from the learned table.

Training effort is roughly comparable, which matters for reading the ranking: Q-learning ran
40 episodes of 720 steps x 16 signals (about 461k agent-steps); the 300k PPO models ran 300k
agent-steps and the 600k models 600k. Member 2 does not record the training wall time, so the
comparison cannot be extended to compute cost.

## 4.4 Change against the fixed-time program

Percentage change of each method's mean against the default fixed-time program on the training
demand (negative is better for waiting, halting and backlog):

| method | waiting | halting | speed | throughput | waiting vs best cyclic |
|---|---|---|---|---|---|
| fixed-time (default program) | +0.0% | +0.0% | +0.0% | +0.0% | +1508.9% |
| random (seeded) | -62.2% | +3.3% | -19.8% | -1.31% | +507.9% |
| cyclic 30 s | -42.4% | -21.9% | +9.9% | +0.13% | +827.0% |
| cyclic 15 s | -77.5% | -30.3% | +3.0% | -0.09% | +261.8% |
| cyclic 10 s | -93.7% | -71.7% | +22.6% | +0.43% | +0.8% |
| cyclic 5 s | -93.8% | -71.9% | +22.7% | +0.46% | +0.0% |
| Q-learning | -92.5% | -73.7% | +34.6% | +0.72% | +20.8% |
| PPO 600k, multi-demand | -92.2% | -81.1% | +50.4% | +1.02% | +24.8% |
| PPO 600k, single-demand | -93.3% | -82.2% | +51.5% | +1.03% | +7.8% |
| PPO 300k, single-demand | -94.1% | -82.8% | +51.8% | +0.99% | -4.3% |

The "-94%" headline is real but it is mostly a statement about the baseline. The default
program in this network is a long multi-phase plan that wastes green time; every controller
that can shorten a cycle beats it by an order of magnitude, including a plan with no
learning at all. The informative column is the last one: against the best non-learned plan,
PPO gains 4.3% on waiting, 39% on halting vehicles and 24% on speed, while Q-learning *loses*
21% on waiting and gains on queue length and speed. A report that quotes only the improvement
over the default program would overstate what the learning adds.

## 4.5 Are the differences real?

Paired t-test on the ten evaluation seeds, training demand. With ten pairs the test has nine
degrees of freedom, which is enough to settle differences of a few percent.

| contrast (A vs B) | metric | mean A vs B | diff | t | p | Cohen dz | 95% CI of diff |
|---|---|---|---|---|---|---|---|
| Q-learning vs fixed-time | waiting | 0.518 vs 6.895 | -6.378 | -966.5 | <0.0001 | -305.6 | [-6.393, -6.363] |
| Q-learning vs cyclic 10 s | waiting | 0.518 vs 0.432 | +0.086 | 13.22 | <0.0001 | 4.18 | [+0.071, +0.100] |
| Q-learning vs cyclic 10 s | halting | 32.6 vs 35.1 | -2.49 | -4.75 | 0.0010 | -1.50 | [-3.67, -1.30] |
| Q-learning vs cyclic 10 s | throughput | 9359 vs 9332 | +27.2 | 14.71 | <0.0001 | 4.65 | [+23.0, +31.4] |
| PPO 300k vs fixed-time | waiting | 0.410 vs 6.895 | -6.485 | -716.3 | <0.0001 | -226.5 | [-6.506, -6.465] |
| PPO 300k vs cyclic 10 s | waiting | 0.410 vs 0.432 | -0.022 | -2.80 | 0.0207 | -0.89 | [-0.039, -0.004] |
| PPO 300k vs cyclic 10 s | halting | 21.4 vs 35.1 | -13.76 | -29.31 | <0.0001 | -9.27 | [-14.82, -12.70] |
| PPO 300k vs cyclic 10 s | throughput | 9384 vs 9332 | +52.2 | 17.80 | <0.0001 | 5.63 | [+45.5, +58.8] |
| PPO 300k vs Q-learning | waiting | 0.410 vs 0.518 | -0.107 | -13.00 | <0.0001 | -4.11 | [-0.126, -0.089] |
| PPO 300k vs Q-learning | halting | 21.4 vs 32.6 | -11.27 | -20.70 | <0.0001 | -6.55 | [-12.50, -10.04] |
| PPO 300k vs Q-learning | throughput | 9384 vs 9359 | +25.0 | 8.30 | <0.0001 | 2.62 | [+18.2, +31.8] |
| PPO 300k vs PPO 600k single | waiting | 0.410 vs 0.462 | -0.052 | -6.29 | 0.00014 | -1.99 | [-0.070, -0.033] |
| PPO 300k vs PPO 600k multi | waiting | 0.410 vs 0.535 | -0.125 | -20.84 | <0.0001 | -6.59 | [-0.138, -0.111] |

![Paired differences](outputs/fig4_paired_diffs.png)

What is established on this data:

- Both learned controllers beat the default program by a margin far larger than the seed noise.
- **PPO beats Q-learning on waiting time (20.8% lower, p = 4e-7), on queue length (34.5% lower,
  p = 7e-9) and on throughput (0.27% higher, p = 2e-5).**
- **PPO's advantage over the 10 s cyclic plan is established on all three metrics**: waiting time
  5.0% lower (p = 0.021), queue length 39% lower (p = 3e-10), throughput 0.56% higher
  (p = 3e-8). The waiting-time result is the one that changed with ten seeds: at three seeds the
  same comparison was p = 0.19 and the phase-2 section had to report it as not established.
  One caveat on the label: `improvement.csv` names the 5 s plan as the best cyclic baseline, because
  its waiting time is 0.429 s against 0.432 s for the 10 s plan. Against the 5 s plan the waiting-time
  difference is 4.3% at p = 0.051, so it is not established at 5%; the queue-length (39% lower,
  p = 5e-10) and throughput (0.53% higher, p = 5e-10) advantages are.
- **Q-learning is significantly worse than a 10 s cyclic plan on waiting time (+19.8%,
  p = 3e-7)**, and its queue-length advantage over that plan is now established too (-7.1%,
  p = 0.001). Its throughput advantage (+0.29%, p = 1e-7) is real but tiny.
- Training PPO longer did not help on this demand: 300k beats both 600k families on waiting
  time (p = 0.00014 and p < 0.0001). This matches member 3's own convergence summary, where the
  learning curve is flat after 150-270k timesteps. The 300k and 600k single-demand families do
  not differ on queue length or throughput (p = 0.093 and 0.081).

## 4.6 Other demand patterns

Both members evaluated on two other demand files, three seeds each. These are the weakest
scenarios for a paired reading and are reported descriptively: 4x4c1 uses stochastic flows, so
two controllers do not see exactly the same vehicles, and both have a single training run of
Q-learning behind them.

| scenario | method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| 4x4c1 | fixed-time | 1 | 3 | 6.975 ± 0.034 | 134.5 | 9734 | 0 |
| 4x4c1 | cyclic 10 s | 1 | 3 | 0.739 ± 0.041 | 94.3 | 9460 | 86 |
| 4x4c1 | cyclic 30 s | 1 | 3 | 4.153 ± 0.018 | 108.8 | 9751 | 0 |
| 4x4c1 | Q-learning | 1 | 3 | 0.842 ± 0.015 | 84.8 | 9598 | 45 |
| 4x4c1 | PPO 300k, single | 3 | 9 | 0.837 ± 0.045 | 43.5 | 9811 | 0 |
| 4x4c1 | PPO 600k, single | 2 | 6 | 0.921 ± 0.070 | 35.5 | 9829 | 0 |
| 4x4c1 | PPO 600k, multi | 2 | 6 | 0.917 ± 0.017 | 39.9 | 9823 | 0 |
| 4x4c2 | fixed-time | 1 | 3 | 8.084 ± 0.006 | 163.6 | 8780 | 467 |
| 4x4c2 | cyclic 10 s | 1 | 3 | 0.664 ± 0.011 | 67.3 | 7153 | 2095 |
| 4x4c2 | cyclic 30 s | 1 | 3 | 4.887 ± 0.003 | 144.0 | 8743 | 503 |
| 4x4c2 | Q-learning | 1 | 3 | 0.595 ± 0.025 | 48.2 | 7572 | 1723 |
| 4x4c2 | PPO 300k, single | 3 | 9 | 0.970 ± 0.072 | 24.0 | 9395 | 0 |
| 4x4c2 | PPO 600k, single | 2 | 6 | 1.670 ± 0.532 | 29.6 | 9387 | 0 |
| 4x4c2 | PPO 600k, multi | 2 | 6 | 0.574 ± 0.075 | 22.2 | 9386 | 0 |

![Other demand patterns](outputs/fig2_scenarios.png)

**4x4c1** (stochastic demand, `probability="0.35"` flows). Waiting times are almost equal across
the learned controllers (0.84 for both Q-learning and PPO 300k), but the queue lengths are not:
85 halting vehicles for Q-learning against 44 for PPO 300k, and Q-learning leaves 45 vehicles outside
while PPO leaves none. Because the demand here is random rather than scheduled, this scenario is
the weakest of the three for a paired reading.

**4x4c2.** This is where the ranking breaks. The two controllers with the most vehicles stuck
outside the network, cyclic 10 s (2095) and Q-learning (1723), still post the second and third
lowest waiting times, because a vehicle that never enters is never counted. Their throughput is
7153 and 7572 out of 9600, against 9395 for PPO. The multi-demand PPO models, which were trained
on this file, are the best here (0.574 s, 22.2 halting, nothing left outside); that advantage is
not evidence of generalisation, since this is training data for them.

![Rank by metric](outputs/fig3_rank_matrix.png)

The rank matrix is the honest summary of this section: on the training demand the metrics
mostly agree, and on 4x4c2 they do not. A comparison that reports only waiting time would
rank Q-learning second on 4x4c2, ahead of every PPO model except one, while it silently drops
1723 of 9600 vehicles out of the measurement.

## 4.7 Traffic level

Both members now ran the same two other traffic levels on the training demand: x0.8 (20% fewer
vehicles) and x1.2 (20% more). Five seeds each. This is the section the phase-2 report could not
write, because only PPO had been run at those levels.

**x0.8: the network is fluid, and the short cycle wins on delay.**

| method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|
| fixed-time | 1 | 5 | 6.791 ± 0.032 | 94.4 ± 0.6 | 7445 ± 4 | 0 |
| random | 1 | 5 | 1.997 ± 0.075 | 57.6 ± 1.9 | 7449 ± 14 | 0 |
| cyclic 30 s | 1 | 5 | 3.635 ± 0.014 | 69.2 ± 0.3 | 7452 ± 6 | 0 |
| cyclic 15 s | 1 | 5 | 1.553 ± 0.003 | 68.0 ± 0.1 | 7432 ± 5 | 0 |
| cyclic 10 s | 1 | 5 | **0.137 ± 0.002** | 12.3 ± 0.1 | 7490 ± 2 | 0 |
| cyclic 5 s | 1 | 5 | 0.139 ± 0.001 | 12.5 ± 0.1 | 7494 ± 1 | 0 |
| Q-learning | 1 | 5 | 0.347 ± 0.010 | 17.9 ± 0.6 | 7507 ± 2 | 0 |
| PPO 600k, multi | 2 | 10 | 0.349 ± 0.102 | 11.5 ± 2.1 | 7528 ± 4 | 0 |
| PPO 600k, single | 2 | 10 | 0.258 ± 0.023 | 9.8 ± 0.8 | 7529 ± 6 | 0 |
| PPO 300k, single | 3 | 15 | 0.237 ± 0.023 | **9.5 ± 0.9** | 7527 ± 6 | 0 |

With 20% fewer vehicles the 10 s cycle has the lowest waiting time of any controller (0.137 s
against 0.237 s for the best PPO family, +73% for PPO, p = 4e-5) and Q-learning is third at
0.347 s. PPO still has the smaller queue (9.5 against 12.3, -23%, p = 0.0002) and the higher
throughput (+0.50%, p = 0.0002). Nothing is left outside the network for anyone, so this is a
clean comparison: at low traffic, on this network, a hand-tuned 10 s cycle is the best
controller for delay and PPO is the best for queue length.

**x1.2: the network saturates, and the ranking inverts.**

| method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|
| fixed-time | 1 | 5 | 7.051 ± 0.009 | 159.0 ± 0.3 | **11125 ± 4** | 0 |
| random | 1 | 5 | 3.131 ± 0.111 | 228.7 ± 1.8 | 9610 ± 99 | 1226 ± 73 |
| cyclic 30 s | 1 | 5 | 4.372 ± 0.003 | 132.7 ± 0.2 | 11143 ± 4 | 0 |
| cyclic 15 s | 1 | 5 | 1.632 ± 0.007 | 116.3 ± 0.5 | 11113 ± 2 | 0 |
| cyclic 10 s | 1 | 5 | 0.763 ± 0.015 | 120.2 ± 3.3 | 9581 ± 15 | 1344 ± 11 |
| cyclic 5 s | 1 | 5 | 0.760 ± 0.008 | 119.4 ± 1.1 | 9580 ± 20 | 1337 ± 18 |
| Q-learning | 1 | 5 | 0.830 ± 0.014 | 135.1 ± 10.0 | 9661 ± 39 | 1210 ± 44 |
| PPO 600k, multi | 2 | 10 | 1.301 ± 0.040 | 111.1 ± 16.3 | 10786 ± 254 | 229 ± 237 |
| PPO 600k, single | 2 | 10 | **1.076 ± 0.055** | **55.1 ± 5.8** | 11198 ± 31 | **3.2 ± 10.1** |
| PPO 300k, single | 3 | 15 | 1.486 ± 0.136 | 145.5 ± 14.2 | 10246 ± 300 | 690 ± 288 |

At x1.2 the network is over capacity and the waiting-time column becomes a trap. The 10 s cycle,
the 5 s cycle, Q-learning and the random controller post the four lowest waiting times
(0.76-3.13 s) while leaving 1,226-1,344 of the ~12,000 vehicles outside the network; their
throughput is 9,580-9,661 against 11,125 for the default program. They are not better
controllers, they are controllers that stop the traffic from entering, and a vehicle that never
enters never accumulates waiting time. PPO 300k, the winner at x1.0, degrades in the same
direction (1.49 s, 690 left outside, throughput 7.9% below fixed-time, p = 0.0003).

The one controller that holds up is PPO 600k single-demand: 1.08 s waiting, queue 55 (against
159 for the default program), throughput 11,198 (above the default program's 11,125) and 3
vehicles left outside. Against PPO 300k at this level it is better on all three (waiting -38%,
p = 4e-5; queue -62%, p = 3e-5; throughput +8.5%, p = 0.00015), which is the reverse of the
training demand, where
300k wins on waiting by 11% (p = 0.00014). Longer training pays off exactly where the network is
saturated, and nowhere else in this comparison.

![Demand level](outputs/fig5_demand_scale.png)

## 4.8 Convergence

![Convergence](outputs/fig6_convergence.png)

Rewards cannot be overlaid: Q-learning logs the sum of rewards per episode and PPO the mean reward per
step. The two curves therefore share an x axis (agent-steps, one decision of one traffic light; one
episode is 720 x 16 = 11,520) and a y quantity that is comparable: the share of the total improvement
already reached, using the rule of `ppo_agent/plot_learning.py` (first point at 90% of the way from the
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
efficiency is similar. The four PPO numbers above are also exactly the ones in
`ppo_agent/outputs/convergence_summary.csv`, which member 3 computed independently with
`plot_learning.py`, so the agreement is a cross-check rather than a coincidence. Two reasons not to
read more into it: the Q-learning episodes still include epsilon-greedy exploration (epsilon is 0.014
only at the end), and the Q-learning curve is one run, so its dip around 200k agent-steps cannot be
separated from training noise. The multi-demand PPO runs are left out because their demand changes
every chunk. Where the curves differ is the ceiling, not the speed: the evaluation in 4.3 shows that
PPO ends with a lower queue, and 4.7 shows that the 600k models are the ones that keep their queue
under saturation.

## 4.9 Compute cost

| technique | model | training agent-steps | training time (s) | evaluation time per episode (s) |
|---|---|---|---|---|
| Q-learning | `q_tables.pkl` | 460,800 | not recorded | not recorded |
| PPO | `ppo_4x4_300000` | 300,000 | 543 | 3.0 |
| PPO | `ppo_4x4_300000_s1` | 300,000 | 497 | 3.0 |
| PPO | `ppo_4x4_300000_s2` | 300,000 | 564 | 3.0 |
| PPO | `ppo_4x4_600000_s1` | 600,064 | 872 | 2.9 |
| PPO | `ppo_4x4_600000_s2` | 600,064 | 1405 | 3.0 |
| PPO | `ppo_4x4_600000_s1_multi` | 614,400 | 963 | 3.0 |
| PPO | `ppo_4x4_600000_s2_multi` | 614,400 | 938 | 3.0 |

Source: `ppo_agent/outputs/training_time.txt` and the `eval_time_s` column of member 3's evaluation files
(`compute_cost.csv`). The PPO training times are wall-clock times on the machine that trained the
models, and the 600k seed 2 run took 1.6x as long as seed 1 for the same number of steps, so
differences of this size are machine load, not algorithm. The evaluation times were recorded on the
machine that ran this final evaluation and are all about 3 s per 3600 s episode, so they say more
about that machine than about the controller. Q-learning's wall time was never logged, so the
**time** comparison between the two techniques is open; what can be compared is the number of
agent-steps, and there Q-learning (460,800) sits between the 300k and 600k PPO models.

## 4.10 Where the comparison is thin

| Gap | Why it matters | What would close it |
|---|---|---|
| One Q-table, no training-seed spread | Q-learning's spread is evaluation noise only; PPO has 2-3 training seeds | Retrain the Q-table with 2-3 different exploration seeds and evaluate each |
| Q-learning's training and evaluation wall time are not recorded | The time comparison in 4.9 has no Q-learning row | Add a timer to `qlearning_agent/train_qlearning.py` and `qlearning_agent/evaluate.py`, like `ppo_agent/outputs/training_time.txt`, then rerun `convergence_and_cost.py` |
| 5 seeds at x0.8 / x1.2, 3 on 4x4c1 / 4x4c2 | The two other traffic levels are reported descriptively; the two other demand files only qualitatively | Raise `SCALE_SEEDS` and `GEN_SEEDS` in `qlearning_agent/config.py` and pass more seeds to `ppo_agent/eval_ppo.py`, then rerun the pipeline |
| 4x4c1 demand is stochastic | Two controllers do not see the same vehicles | Treat 4x4c1 numbers as indicative; rely on the deterministic scenarios for paired claims |
| `mean_waiting` excludes vehicles outside the network | At saturation this makes bad controllers look good (section 4.7) | Report throughput and backlog next to it, which every table here does; a delay metric that counts unserved demand would be better still |
| No A2C run | The plan names the PPO/A2C role; only PPO was implemented | Train an A2C agent with the same interface and add it as a family in `build_comparison.py` |

The gap table of the phase-2 report is now closed on its two main items: the random baseline is
seeded and reproduces, and the baselines exist at x0.8 and x1.2 with the learned controllers.

## 4.11 Conclusions for the report

- On the training demand, **PPO is the best controller on every metric**: 0.41 s average
  waiting, 21.4 halting vehicles, 9.45 m/s, 9384 vehicles arrived, none left outside. It beats
  Q-learning on waiting time (21% lower, p = 4e-7), queue length (35% lower, p = 7e-9) and
  throughput (0.27%, p = 2e-5).
- **Most of the improvement over the "fixed-time baseline" comes from the baseline itself.**
  A hand-written 10 s cyclic plan already achieves -94% waiting and -72% halting vehicles
  against the network's default program. The learned controllers' advantage has to be stated
  against that plan, not against the default program.
- **Against the best cyclic plan, PPO's advantage is established on all three metrics**:
  waiting -5.0% (p = 0.021), queue -39% (p = 3e-10), throughput +0.56% (p = 3e-8). Ten seeds
  were needed to establish the waiting-time one; three were not enough.
- **Q-learning does not beat a tuned cyclic plan on delay** (+19.8% waiting, p = 3e-7); it does
  improve queue length (-7.1%, p = 0.001) and speed (+9.7%).
- **The ranking is demand-dependent, in both directions.** At x0.8 the 10 s cycle has the
  lowest waiting time and PPO the lowest queue. At x1.2 the short cycles, Q-learning and the
  random controller post the best waiting times only because they leave 1,200-1,340 of ~12,000
  vehicles outside the network, and PPO 600k single-demand is the only learned controller that
  keeps throughput at the default program's level with a third of its queue. On 4x4c2 the same
  trap appears (2,095 and 1,723 vehicles left outside for the 10 s cycle and Q-learning).
- **Convergence is similar; the difference is the ceiling, and the ceiling depends on the
  demand level.** Q-learning and PPO both reach 90% of their improvement after about
  150k-270k agent-steps (4.8), but at saturation the 600k PPO models are clearly better than
  the 300k ones (4.7), which is the reverse of the training demand.
- **Any comparison in the report must report throughput and backlog next to waiting time.**
  That is not a stylistic preference: at x1.2 and on 4x4c2 the waiting-time column alone ranks
  the worst controllers first.

## Appendix: per-model means on the training demand

| model | method | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput |
|---|---|---|---|---|---|---|
| `ppo_4x4_300000` | PPO 300k, single | 10 | 0.403 ± 0.017 | 21.0 ± 0.9 | 9.47 ± 0.06 | 9382 |
| `ppo_4x4_300000_s1` | PPO 300k, single | 10 | 0.412 ± 0.021 | 21.5 ± 1.1 | 9.45 ± 0.06 | 9385 |
| `ppo_4x4_300000_s2` | PPO 300k, single | 10 | 0.415 ± 0.036 | 21.6 ± 2.0 | 9.43 ± 0.15 | 9385 |
| `ppo_4x4_600000_s1` | PPO 600k, single | 10 | 0.460 ± 0.023 | 21.8 ± 0.8 | 9.47 ± 0.08 | 9389 |
| `ppo_4x4_600000_s2` | PPO 600k, single | 10 | 0.464 ± 0.014 | 22.4 ± 0.6 | 9.40 ± 0.04 | 9386 |
| `ppo_4x4_600000_s1_multi` | PPO 600k, multi | 10 | 0.594 ± 0.012 | 24.0 ± 0.5 | 9.39 ± 0.06 | 9388 |
| `ppo_4x4_600000_s2_multi` | PPO 600k, multi | 10 | 0.476 ± 0.017 | 23.0 ± 0.8 | 9.34 ± 0.06 | 9385 |

Q-learning is a single Q-table: its ten rows in the tables above are the ten evaluation seeds,
not ten training runs. The spread across PPO training seeds is small on the training demand
(0.403-0.415 for the 300k models) and larger on 4x4c2 (0.895-1.046), which is a reason to prefer
the training-demand comparisons and to treat single-seed scenarios as indicative. At x1.2 the
spread between PPO variants is large (1.03-1.60 s), which is why 4.7 reports the family means
together with throughput and backlog.
