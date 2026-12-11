### Table 1. Training demand (4x4c1c2c1c2, x1.0), seeds 100-102

| method | models | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| fixed-time | 1 | 3 | 6.906 ± 0.018 | 124.6 ± 0.5 | 6.22 ± 0.02 | 9290 ± 5 | 0.0 |
| random | 1 | 3 | 2.810 ± 0.254 | 139.3 ± 13.5 | 4.81 ± 0.25 | 9132 ± 49 | 16.0 |
| cyclic-30s | 1 | 3 | 3.971 ± 0.013 | 96.9 ± 0.3 | 6.86 ± 0.01 | 9307 ± 6 | 0.0 |
| cyclic-15s | 1 | 3 | 1.547 ± 0.006 | 86.5 ± 0.2 | 6.42 ± 0.00 | 9284 ± 5 | 0.0 |
| cyclic-10s | 1 | 3 | 0.426 ± 0.010 | 34.7 ± 0.7 | 7.65 ± 0.03 | 9334 ± 2 | 0.0 |
| cyclic-5s | 1 | 3 | 0.427 ± 0.006 | 34.8 ± 0.6 | 7.64 ± 0.03 | 9336 ± 2 | 0.0 |
| q-learning | 1 | 3 | 0.520 ± 0.021 | 32.8 ± 1.6 | 8.37 ± 0.11 | 9362 ± 9 | 0.0 |
| ppo600k-multi | 2 | 6 | 0.531 ± 0.078 | 23.3 ± 1.2 | 9.37 ± 0.07 | 9390 ± 13 | 0.0 |
| ppo600k-single | 2 | 6 | 0.459 ± 0.015 | 22.1 ± 0.6 | 9.43 ± 0.05 | 9386 ± 6 | 0.0 |
| ppo300k-single | 3 | 9 | 0.401 ± 0.017 | 20.9 ± 1.0 | 9.50 ± 0.06 | 9386 ± 10 | 0.0 |

### Table 2. Other demand patterns (x1.0)

| scenario | method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| c1 | fixed-time | 1 | 1 | 6.969 ± n/a | 134.7 ± n/a | 9743 | 0.0 |
| c1 | cyclic-30s | 1 | 1 | 4.170 ± n/a | 109.4 ± n/a | 9763 | 0.0 |
| c1 | cyclic-10s | 1 | 1 | 0.787 ± n/a | 107.6 ± n/a | 9526 | 32.0 |
| c1 | q-learning | 1 | 1 | 0.830 ± n/a | 91.7 ± n/a | 9610 | 45.0 |
| c1 | ppo600k-multi | 2 | 6 | 0.917 ± 0.017 | 39.9 ± 3.2 | 9823 | 0.0 |
| c1 | ppo600k-single | 2 | 6 | 0.921 ± 0.070 | 35.5 ± 1.1 | 9829 | 0.0 |
| c1 | ppo300k-single | 1 | 3 | 0.827 ± 0.058 | 43.5 ± 4.0 | 9808 | 0.0 |
| c2 | fixed-time | 1 | 1 | 8.076 ± n/a | 163.9 ± n/a | 8780 | 463.0 |
| c2 | cyclic-30s | 1 | 1 | 4.884 ± n/a | 144.1 ± n/a | 8744 | 504.0 |
| c2 | cyclic-10s | 1 | 1 | 0.652 ± n/a | 66.5 ± n/a | 7133 | 2101.0 |
| c2 | q-learning | 1 | 1 | 0.575 ± n/a | 45.5 ± n/a | 7569 | 1755.0 |
| c2 | ppo600k-multi | 2 | 6 | 0.574 ± 0.075 | 22.2 ± 0.6 | 9386 | 0.0 |
| c2 | ppo600k-single | 2 | 6 | 1.670 ± 0.532 | 29.6 ± 4.9 | 9387 | 0.0 |
| c2 | ppo300k-single | 3 | 9 | 0.970 ± 0.072 | 24.0 ± 0.9 | 9395 | 0.0 |

### Table 3. Change vs the fixed-time program (%)

| method | waiting | halting | speed | throughput | waiting vs best cyclic |
|---|---|---|---|---|---|
| fixed-time | +0.0 | +0.0 | +0.0 | +0.0 | +1521.2 |
| random | -59.3 | +11.8 | -22.7 | -1.7 | +559.6 |
| cyclic-30s | -42.5 | -22.2 | +10.2 | +0.2 | +832.1 |
| cyclic-15s | -77.6 | -30.6 | +3.2 | -0.1 | +263.3 |
| cyclic-10s | -93.8 | -72.1 | +23.0 | +0.5 | +0.0 |
| cyclic-5s | -93.8 | -72.1 | +22.9 | +0.5 | +0.2 |
| q-learning | -92.5 | -73.7 | +34.6 | +0.8 | +22.1 |
| ppo600k-multi | -92.3 | -81.3 | +50.7 | +1.1 | +24.6 |
| ppo600k-single | -93.3 | -82.3 | +51.7 | +1.0 | +7.8 |
| ppo300k-single | -94.2 | -83.3 | +52.8 | +1.0 | -5.8 |

### Table 4. Paired tests on the training demand (n = 3 evaluation seeds)

| contrast (A vs B) | metric | mean A vs B | diff | t | p | Cohen dz | 95% CI of diff |
|---|---|---|---|---|---|---|---|
| q-learning vs fixed-time | mean_waiting | 0.520 vs 6.906 | -6.386 | -314.45 | 0.0000 | -181.55 | [-6.473, -6.298] |
| q-learning vs fixed-time | mean_queue | 32.768 vs 124.562 | -91.795 | -79.17 | 0.0002 | -45.71 | [-96.783, -86.806] |
| q-learning vs fixed-time | throughput | 9361.667 vs 9289.667 | +72.000 | 10.81 | 0.0084 | 6.24 | [+43.352, +100.648] |
| q-learning vs cyclic-5s | mean_waiting | 0.520 vs 0.427 | +0.093 | 6.01 | 0.0266 | 3.47 | [+0.027, +0.160] |
| q-learning vs cyclic-5s | mean_queue | 32.768 vs 34.774 | -2.006 | -1.57 | 0.2561 | -0.91 | [-7.490, +3.478] |
| q-learning vs cyclic-5s | throughput | 9361.667 vs 9336.333 | +25.333 | 5.85 | 0.0280 | 3.38 | [+6.689, +43.978] |
| q-learning vs cyclic-10s | mean_waiting | 0.520 vs 0.426 | +0.094 | 6.78 | 0.0210 | 3.92 | [+0.035, +0.154] |
| q-learning vs cyclic-10s | mean_queue | 32.768 vs 34.698 | -1.930 | -1.72 | 0.2280 | -0.99 | [-6.766, +2.905] |
| q-learning vs cyclic-10s | throughput | 9361.667 vs 9334.000 | +27.667 | 4.99 | 0.0379 | 2.88 | [+3.797, +51.537] |
| q-learning vs random | mean_waiting | 0.520 vs 2.810 | -2.289 | -14.85 | 0.0045 | -8.57 | [-2.953, -1.626] |
| q-learning vs random | mean_queue | 32.768 vs 139.258 | -106.490 | -12.98 | 0.0059 | -7.49 | [-141.789, -71.192] |
| q-learning vs random | throughput | 9361.667 vs 9132.000 | +229.667 | 7.14 | 0.0191 | 4.12 | [+91.259, +368.074] |
| ppo300k-single vs fixed-time | mean_waiting | 0.401 vs 6.906 | -6.505 | -506.72 | 0.0000 | -292.56 | [-6.560, -6.450] |
| ppo300k-single vs fixed-time | mean_queue | 20.859 vs 124.562 | -103.703 | -171.90 | 0.0000 | -99.24 | [-106.299, -101.107] |
| ppo300k-single vs fixed-time | throughput | 9385.667 vs 9289.667 | +96.000 | 27.34 | 0.0013 | 15.78 | [+80.890, +111.110] |
| ppo300k-single vs cyclic-5s | mean_waiting | 0.401 vs 0.427 | -0.026 | -2.27 | 0.1507 | -1.31 | [-0.075, +0.023] |
| ppo300k-single vs cyclic-5s | mean_queue | 20.859 vs 34.774 | -13.914 | -18.29 | 0.0030 | -10.56 | [-17.188, -10.641] |
| ppo300k-single vs cyclic-5s | throughput | 9385.667 vs 9336.333 | +49.333 | 11.38 | 0.0076 | 6.57 | [+30.689, +67.978] |
| ppo300k-single vs cyclic-10s | mean_waiting | 0.401 vs 0.426 | -0.025 | -1.93 | 0.1938 | -1.11 | [-0.081, +0.031] |
| ppo300k-single vs cyclic-10s | mean_queue | 20.859 vs 34.698 | -13.838 | -16.13 | 0.0038 | -9.31 | [-17.530, -10.147] |
| ppo300k-single vs cyclic-10s | throughput | 9385.667 vs 9334.000 | +51.667 | 8.09 | 0.0149 | 4.67 | [+24.191, +79.142] |
| ppo300k-single vs q-learning | mean_waiting | 0.401 vs 0.520 | -0.119 | -14.33 | 0.0048 | -8.28 | [-0.155, -0.083] |
| ppo300k-single vs q-learning | mean_queue | 20.859 vs 32.768 | -11.908 | -18.32 | 0.0030 | -10.58 | [-14.706, -9.111] |
| ppo300k-single vs q-learning | throughput | 9385.667 vs 9361.667 | +24.000 | 3.84 | 0.0615 | 2.22 | [-2.870, +50.870] |
| ppo300k-single vs ppo600k-single | mean_waiting | 0.401 vs 0.459 | -0.058 | -6.28 | 0.0244 | -3.63 | [-0.098, -0.018] |
| ppo300k-single vs ppo600k-single | mean_queue | 20.859 vs 22.077 | -1.218 | -2.07 | 0.1741 | -1.20 | [-3.747, +1.311] |
| ppo300k-single vs ppo600k-single | throughput | 9385.667 vs 9385.500 | +0.167 | 0.04 | 0.9709 | 0.02 | [-17.237, +17.570] |
| ppo300k-single vs ppo600k-multi | mean_waiting | 0.401 vs 0.531 | -0.130 | -13.41 | 0.0055 | -7.74 | [-0.171, -0.088] |
| ppo300k-single vs ppo600k-multi | mean_queue | 20.859 vs 23.297 | -2.437 | -3.90 | 0.0600 | -2.25 | [-5.129, +0.254] |
| ppo300k-single vs ppo600k-multi | throughput | 9385.667 vs 9390.167 | -4.500 | -1.44 | 0.2863 | -0.83 | [-17.935, +8.935] |

### Table A1. Per-model means on the training demand (spread across training seeds)

| model | method | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput |
|---|---|---|---|---|---|---|
| ppo_4x4_600000_s1_multi | ppo600k-multi | 3 | 0.602 ± 0.006 | 24.3 ± 0.6 | 9.37 ± 0.10 | 9389 |
| ppo_4x4_600000_s2_multi | ppo600k-multi | 3 | 0.459 ± 0.006 | 22.3 ± 0.4 | 9.37 ± 0.04 | 9392 |
| ppo_4x4_600000_s1 | ppo600k-single | 3 | 0.457 ± 0.015 | 21.8 ± 0.5 | 9.46 ± 0.05 | 9383 |
| ppo_4x4_600000_s2 | ppo600k-single | 3 | 0.462 ± 0.018 | 22.3 ± 0.7 | 9.41 ± 0.05 | 9388 |
| ppo_4x4_300000_s1 | ppo300k-single | 3 | 0.401 ± 0.009 | 20.8 ± 0.6 | 9.51 ± 0.04 | 9384 |
| ppo_4x4_300000_s2 | ppo300k-single | 3 | 0.399 ± 0.033 | 20.8 ± 1.8 | 9.50 ± 0.11 | 9389 |
| ppo_4x4_300000 | ppo300k-single | 3 | 0.403 ± 0.002 | 20.9 ± 0.2 | 9.50 ± 0.01 | 9384 |

Q-learning is a single Q-table: its three rows in Table 1 are the three evaluation seeds, not three training runs.

