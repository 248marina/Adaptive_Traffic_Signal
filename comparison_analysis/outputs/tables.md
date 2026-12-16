### Table 1. Training demand (4x4c1c2c1c2, x1.0), seeds 100-109

| method | models | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| fixed-time | 1 | 10 | 6.895 ± 0.014 | 124.3 ± 0.3 | 6.23 ± 0.01 | 9292 ± 6 | 0.0 |
| random | 1 | 10 | 2.605 ± 0.090 | 128.4 ± 5.7 | 4.99 ± 0.12 | 9170 ± 38 | 0.7 |
| cyclic-30s | 1 | 10 | 3.973 ± 0.011 | 97.1 ± 0.3 | 6.84 ± 0.01 | 9304 ± 6 | 0.0 |
| cyclic-15s | 1 | 10 | 1.551 ± 0.005 | 86.6 ± 0.2 | 6.41 ± 0.01 | 9283 ± 3 | 0.0 |
| cyclic-10s | 1 | 10 | 0.432 ± 0.011 | 35.1 ± 0.8 | 7.63 ± 0.03 | 9332 ± 4 | 0.0 |
| cyclic-5s | 1 | 10 | 0.429 ± 0.007 | 34.9 ± 0.6 | 7.64 ± 0.03 | 9334 ± 3 | 0.0 |
| q-learning | 1 | 10 | 0.518 ± 0.015 | 32.6 ± 1.3 | 8.38 ± 0.09 | 9359 ± 6 | 0.0 |
| ppo600k-multi | 2 | 20 | 0.535 ± 0.062 | 23.5 ± 0.8 | 9.36 ± 0.07 | 9386 ± 9 | 0.0 |
| ppo600k-single | 2 | 20 | 0.462 ± 0.019 | 22.1 ± 0.8 | 9.44 ± 0.07 | 9388 ± 6 | 0.0 |
| ppo300k-single | 3 | 30 | 0.410 ± 0.026 | 21.4 ± 1.4 | 9.45 ± 0.10 | 9384 ± 9 | 0.0 |

### Table 2. Other demand patterns (x1.0)

| scenario | method | models | runs | avg waiting (s) | avg halting | throughput | backlogged |
|---|---|---|---|---|---|---|---|
| c1 | fixed-time | 1 | 3 | 6.975 ± 0.034 | 134.5 ± 2.7 | 9734 | 0.0 |
| c1 | cyclic-30s | 1 | 3 | 4.153 ± 0.018 | 108.8 ± 1.9 | 9751 | 0.0 |
| c1 | cyclic-10s | 1 | 3 | 0.739 ± 0.041 | 94.3 ± 12.2 | 9460 | 85.7 |
| c1 | q-learning | 1 | 3 | 0.842 ± 0.015 | 84.8 ± 6.9 | 9598 | 44.7 |
| c1 | ppo600k-multi | 2 | 6 | 0.917 ± 0.017 | 39.9 ± 3.2 | 9823 | 0.0 |
| c1 | ppo600k-single | 2 | 6 | 0.921 ± 0.070 | 35.5 ± 1.1 | 9829 | 0.0 |
| c1 | ppo300k-single | 3 | 9 | 0.837 ± 0.045 | 43.5 ± 3.4 | 9811 | 0.0 |
| c2 | fixed-time | 1 | 3 | 8.084 ± 0.006 | 163.6 ± 0.4 | 8780 | 466.7 |
| c2 | cyclic-30s | 1 | 3 | 4.887 ± 0.003 | 144.0 ± 0.2 | 8743 | 503.3 |
| c2 | cyclic-10s | 1 | 3 | 0.664 ± 0.011 | 67.3 ± 2.1 | 7153 | 2095.0 |
| c2 | q-learning | 1 | 3 | 0.595 ± 0.025 | 48.2 ± 3.4 | 7572 | 1723.0 |
| c2 | ppo600k-multi | 2 | 6 | 0.574 ± 0.075 | 22.2 ± 0.6 | 9386 | 0.0 |
| c2 | ppo600k-single | 2 | 6 | 1.670 ± 0.532 | 29.6 ± 4.9 | 9387 | 0.0 |
| c2 | ppo300k-single | 3 | 9 | 0.970 ± 0.072 | 24.0 ± 0.9 | 9395 | 0.0 |

### Table 3. Change vs the fixed-time program (%)

| method | waiting | halting | speed | throughput | waiting vs best cyclic |
|---|---|---|---|---|---|
| fixed-time | +0.0 | +0.0 | +0.0 | +0.0 | +1508.9 |
| random | -62.2 | +3.3 | -19.8 | -1.3 | +507.9 |
| cyclic-30s | -42.4 | -21.9 | +9.9 | +0.1 | +827.0 |
| cyclic-15s | -77.5 | -30.3 | +3.0 | -0.1 | +261.8 |
| cyclic-10s | -93.7 | -71.7 | +22.6 | +0.4 | +0.8 |
| cyclic-5s | -93.8 | -71.9 | +22.7 | +0.5 | +0.0 |
| q-learning | -92.5 | -73.7 | +34.6 | +0.7 | +20.8 |
| ppo600k-multi | -92.2 | -81.1 | +50.4 | +1.0 | +24.8 |
| ppo600k-single | -93.3 | -82.2 | +51.5 | +1.0 | +7.8 |
| ppo300k-single | -94.1 | -82.8 | +51.8 | +1.0 | -4.3 |

### Table 4. Paired tests on the training demand (n = 3 evaluation seeds)

| contrast (A vs B) | metric | mean A vs B | diff | t | p | Cohen dz | 95% CI of diff |
|---|---|---|---|---|---|---|---|
| q-learning vs fixed-time | mean_waiting | 0.518 vs 6.895 | -6.378 | -966.49 | 0.0000 | -305.63 | [-6.393, -6.363] |
| q-learning vs fixed-time | mean_queue | 32.639 vs 124.310 | -91.671 | -211.07 | 0.0000 | -66.75 | [-92.653, -90.688] |
| q-learning vs fixed-time | throughput | 9358.900 vs 9291.600 | +67.300 | 22.11 | 0.0000 | 6.99 | [+60.413, +74.187] |
| q-learning vs fixed-time | mean_waiting | 0.347 vs 6.791 | -6.443 | -536.56 | 0.0000 | -239.96 | [-6.477, -6.410] |
| q-learning vs fixed-time | mean_queue | 17.867 vs 94.397 | -76.531 | -312.80 | 0.0000 | -139.89 | [-77.210, -75.851] |
| q-learning vs fixed-time | throughput | 7506.800 vs 7444.800 | +62.000 | 25.52 | 0.0000 | 11.42 | [+55.256, +68.744] |
| q-learning vs fixed-time | mean_waiting | 0.830 vs 7.051 | -6.221 | -1679.54 | 0.0000 | -751.11 | [-6.231, -6.211] |
| q-learning vs fixed-time | mean_queue | 135.093 vs 158.971 | -23.879 | -5.36 | 0.0059 | -2.40 | [-36.258, -11.499] |
| q-learning vs fixed-time | throughput | 9661.200 vs 11125.000 | -1463.800 | -76.57 | 0.0000 | -34.24 | [-1516.876, -1410.724] |
| q-learning vs cyclic-5s | mean_waiting | 0.518 vs 0.429 | +0.089 | 17.16 | 0.0000 | 5.42 | [+0.077, +0.101] |
| q-learning vs cyclic-5s | mean_queue | 32.639 vs 34.904 | -2.265 | -5.10 | 0.0006 | -1.61 | [-3.270, -1.261] |
| q-learning vs cyclic-5s | throughput | 9358.900 vs 9334.400 | +24.500 | 13.45 | 0.0000 | 4.25 | [+20.380, +28.620] |
| q-learning vs cyclic-5s | mean_waiting | 0.347 vs 0.139 | +0.209 | 46.20 | 0.0000 | 20.66 | [+0.196, +0.221] |
| q-learning vs cyclic-5s | mean_queue | 17.867 vs 12.452 | +5.415 | 18.07 | 0.0001 | 8.08 | [+4.583, +6.247] |
| q-learning vs cyclic-5s | throughput | 7506.800 vs 7494.200 | +12.600 | 13.59 | 0.0002 | 6.08 | [+10.025, +15.175] |
| q-learning vs cyclic-5s | mean_waiting | 0.830 vs 0.760 | +0.070 | 8.62 | 0.0010 | 3.85 | [+0.047, +0.093] |
| q-learning vs cyclic-5s | mean_queue | 135.093 vs 119.395 | +15.698 | 3.20 | 0.0328 | 1.43 | [+2.095, +29.301] |
| q-learning vs cyclic-5s | throughput | 9661.200 vs 9580.400 | +80.800 | 3.38 | 0.0279 | 1.51 | [+14.366, +147.234] |
| q-learning vs cyclic-10s | mean_waiting | 0.518 vs 0.432 | +0.086 | 13.22 | 0.0000 | 4.18 | [+0.071, +0.100] |
| q-learning vs cyclic-10s | mean_queue | 32.639 vs 35.126 | -2.486 | -4.75 | 0.0010 | -1.50 | [-3.671, -1.302] |
| q-learning vs cyclic-10s | throughput | 9358.900 vs 9331.700 | +27.200 | 14.71 | 0.0000 | 4.65 | [+23.018, +31.382] |
| q-learning vs cyclic-10s | mean_waiting | 0.347 vs 0.137 | +0.210 | 43.72 | 0.0000 | 19.55 | [+0.197, +0.224] |
| q-learning vs cyclic-10s | mean_queue | 17.867 vs 12.316 | +5.551 | 16.70 | 0.0001 | 7.47 | [+4.628, +6.474] |
| q-learning vs cyclic-10s | throughput | 7506.800 vs 7490.000 | +16.800 | 10.15 | 0.0005 | 4.54 | [+12.204, +21.396] |
| q-learning vs cyclic-10s | mean_waiting | 0.830 vs 0.763 | +0.067 | 7.92 | 0.0014 | 3.54 | [+0.043, +0.090] |
| q-learning vs cyclic-10s | mean_queue | 135.093 vs 120.181 | +14.911 | 3.39 | 0.0276 | 1.52 | [+2.695, +27.127] |
| q-learning vs cyclic-10s | throughput | 9661.200 vs 9581.400 | +79.800 | 3.42 | 0.0268 | 1.53 | [+14.963, +144.637] |
| q-learning vs random | mean_waiting | 0.518 vs 2.605 | -2.088 | -65.46 | 0.0000 | -20.70 | [-2.160, -2.015] |
| q-learning vs random | mean_queue | 32.639 vs 128.360 | -95.721 | -46.58 | 0.0000 | -14.73 | [-100.369, -91.072] |
| q-learning vs random | throughput | 9358.900 vs 9170.100 | +188.800 | 15.18 | 0.0000 | 4.80 | [+160.663, +216.937] |
| q-learning vs random | mean_waiting | 0.347 vs 1.997 | -1.649 | -50.20 | 0.0000 | -22.45 | [-1.741, -1.558] |
| q-learning vs random | mean_queue | 17.867 vs 57.584 | -39.717 | -51.04 | 0.0000 | -22.83 | [-41.877, -37.557] |
| q-learning vs random | throughput | 7506.800 vs 7449.400 | +57.400 | 10.14 | 0.0005 | 4.53 | [+41.679, +73.121] |
| q-learning vs random | mean_waiting | 0.830 vs 3.131 | -2.302 | -48.90 | 0.0000 | -21.87 | [-2.432, -2.171] |
| q-learning vs random | mean_queue | 135.093 vs 228.740 | -93.648 | -19.11 | 0.0000 | -8.55 | [-107.255, -80.040] |
| q-learning vs random | throughput | 9661.200 vs 9610.000 | +51.200 | 1.47 | 0.2159 | 0.66 | [-45.596, +147.996] |
| ppo300k-single vs fixed-time | mean_waiting | 0.410 vs 6.895 | -6.485 | -716.30 | 0.0000 | -226.51 | [-6.506, -6.465] |
| ppo300k-single vs fixed-time | mean_queue | 21.368 vs 124.310 | -102.942 | -248.55 | 0.0000 | -78.60 | [-103.879, -102.005] |
| ppo300k-single vs fixed-time | throughput | 9383.867 vs 9291.600 | +92.267 | 54.62 | 0.0000 | 17.27 | [+88.445, +96.088] |
| ppo300k-single vs fixed-time | mean_waiting | 0.237 vs 6.791 | -6.554 | -479.70 | 0.0000 | -214.53 | [-6.592, -6.516] |
| ppo300k-single vs fixed-time | mean_queue | 9.470 vs 94.397 | -84.927 | -312.82 | 0.0000 | -139.90 | [-85.681, -84.174] |
| ppo300k-single vs fixed-time | throughput | 7527.133 vs 7444.800 | +82.333 | 25.38 | 0.0000 | 11.35 | [+73.327, +91.340] |
| ppo300k-single vs fixed-time | mean_waiting | 1.486 vs 7.051 | -5.565 | -200.27 | 0.0000 | -89.56 | [-5.642, -5.488] |
| ppo300k-single vs fixed-time | mean_queue | 145.467 vs 158.971 | -13.505 | -2.98 | 0.0408 | -1.33 | [-26.095, -0.915] |
| ppo300k-single vs fixed-time | throughput | 10245.933 vs 11125.000 | -879.067 | -12.15 | 0.0003 | -5.43 | [-1079.981, -678.152] |
| ppo300k-single vs cyclic-5s | mean_waiting | 0.410 vs 0.429 | -0.018 | -2.25 | 0.0508 | -0.71 | [-0.037, +0.000] |
| ppo300k-single vs cyclic-5s | mean_queue | 21.368 vs 34.904 | -13.537 | -27.82 | 0.0000 | -8.80 | [-14.637, -12.436] |
| ppo300k-single vs cyclic-5s | throughput | 9383.867 vs 9334.400 | +49.467 | 27.68 | 0.0000 | 8.75 | [+45.424, +53.509] |
| ppo300k-single vs cyclic-5s | mean_waiting | 0.237 vs 0.139 | +0.098 | 16.31 | 0.0001 | 7.29 | [+0.082, +0.115] |
| ppo300k-single vs cyclic-5s | mean_queue | 9.470 vs 12.452 | -2.982 | -11.68 | 0.0003 | -5.22 | [-3.691, -2.273] |
| ppo300k-single vs cyclic-5s | throughput | 7527.133 vs 7494.200 | +32.933 | 17.16 | 0.0001 | 7.68 | [+27.606, +38.261] |
| ppo300k-single vs cyclic-5s | mean_waiting | 1.486 vs 0.760 | +0.726 | 32.48 | 0.0000 | 14.52 | [+0.664, +0.788] |
| ppo300k-single vs cyclic-5s | mean_queue | 145.467 vs 119.395 | +26.072 | 6.11 | 0.0036 | 2.73 | [+14.222, +37.922] |
| ppo300k-single vs cyclic-5s | throughput | 10245.933 vs 9580.400 | +665.533 | 9.12 | 0.0008 | 4.08 | [+462.957, +868.110] |
| ppo300k-single vs cyclic-10s | mean_waiting | 0.410 vs 0.432 | -0.022 | -2.80 | 0.0207 | -0.89 | [-0.039, -0.004] |
| ppo300k-single vs cyclic-10s | mean_queue | 21.368 vs 35.126 | -13.758 | -29.31 | 0.0000 | -9.27 | [-14.820, -12.696] |
| ppo300k-single vs cyclic-10s | throughput | 9383.867 vs 9331.700 | +52.167 | 17.80 | 0.0000 | 5.63 | [+45.537, +58.796] |
| ppo300k-single vs cyclic-10s | mean_waiting | 0.237 vs 0.137 | +0.100 | 19.25 | 0.0000 | 8.61 | [+0.086, +0.114] |
| ppo300k-single vs cyclic-10s | mean_queue | 9.470 vs 12.316 | -2.846 | -12.84 | 0.0002 | -5.74 | [-3.461, -2.231] |
| ppo300k-single vs cyclic-10s | throughput | 7527.133 vs 7490.000 | +37.133 | 12.89 | 0.0002 | 5.77 | [+29.137, +45.130] |
| ppo300k-single vs cyclic-10s | mean_waiting | 1.486 vs 0.763 | +0.723 | 26.24 | 0.0000 | 11.74 | [+0.646, +0.799] |
| ppo300k-single vs cyclic-10s | mean_queue | 145.467 vs 120.181 | +25.285 | 4.59 | 0.0101 | 2.05 | [+9.989, +40.582] |
| ppo300k-single vs cyclic-10s | throughput | 10245.933 vs 9581.400 | +664.533 | 9.75 | 0.0006 | 4.36 | [+475.347, +853.720] |
| ppo300k-single vs q-learning | mean_waiting | 0.410 vs 0.518 | -0.107 | -13.00 | 0.0000 | -4.11 | [-0.126, -0.089] |
| ppo300k-single vs q-learning | mean_queue | 21.368 vs 32.639 | -11.271 | -20.70 | 0.0000 | -6.55 | [-12.503, -10.040] |
| ppo300k-single vs q-learning | throughput | 9383.867 vs 9358.900 | +24.967 | 8.30 | 0.0000 | 2.62 | [+18.158, +31.775] |
| ppo300k-single vs q-learning | mean_waiting | 0.237 vs 0.347 | -0.110 | -18.01 | 0.0001 | -8.05 | [-0.127, -0.093] |
| ppo300k-single vs q-learning | mean_queue | 9.470 vs 17.867 | -8.397 | -22.85 | 0.0000 | -10.22 | [-9.417, -7.377] |
| ppo300k-single vs q-learning | throughput | 7527.133 vs 7506.800 | +20.333 | 14.42 | 0.0001 | 6.45 | [+16.418, +24.249] |
| ppo300k-single vs q-learning | mean_waiting | 1.486 vs 0.830 | +0.656 | 22.58 | 0.0000 | 10.10 | [+0.575, +0.737] |
| ppo300k-single vs q-learning | mean_queue | 145.467 vs 135.093 | +10.374 | 1.20 | 0.2957 | 0.54 | [-13.592, +34.341] |
| ppo300k-single vs q-learning | throughput | 10245.933 vs 9661.200 | +584.733 | 6.75 | 0.0025 | 3.02 | [+344.268, +825.199] |
| ppo300k-single vs ppo600k-single | mean_waiting | 0.410 vs 0.462 | -0.052 | -6.29 | 0.0001 | -1.99 | [-0.070, -0.033] |
| ppo300k-single vs ppo600k-single | mean_queue | 21.368 vs 22.128 | -0.760 | -1.88 | 0.0930 | -0.59 | [-1.676, +0.155] |
| ppo300k-single vs ppo600k-single | throughput | 9383.867 vs 9387.650 | -3.783 | -1.96 | 0.0811 | -0.62 | [-8.140, +0.573] |
| ppo300k-single vs ppo600k-single | mean_waiting | 0.237 vs 0.258 | -0.021 | -3.56 | 0.0236 | -1.59 | [-0.038, -0.005] |
| ppo300k-single vs ppo600k-single | mean_queue | 9.470 vs 9.788 | -0.318 | -1.27 | 0.2726 | -0.57 | [-1.013, +0.377] |
| ppo300k-single vs ppo600k-single | throughput | 7527.133 vs 7528.800 | -1.667 | -0.87 | 0.4326 | -0.39 | [-6.975, +3.642] |
| ppo300k-single vs ppo600k-single | mean_waiting | 1.486 vs 1.076 | +0.410 | 19.60 | 0.0000 | 8.76 | [+0.352, +0.468] |
| ppo300k-single vs ppo600k-single | mean_queue | 145.467 vs 55.111 | +90.355 | 21.46 | 0.0000 | 9.60 | [+78.665, +102.046] |
| ppo300k-single vs ppo600k-single | throughput | 10245.933 vs 11197.700 | -951.767 | -14.11 | 0.0001 | -6.31 | [-1139.065, -764.468] |
| ppo300k-single vs ppo600k-multi | mean_waiting | 0.410 vs 0.535 | -0.125 | -20.84 | 0.0000 | -6.59 | [-0.138, -0.111] |
| ppo300k-single vs ppo600k-multi | mean_queue | 21.368 vs 23.507 | -2.139 | -6.37 | 0.0001 | -2.01 | [-2.899, -1.379] |
| ppo300k-single vs ppo600k-multi | throughput | 9383.867 vs 9386.450 | -2.583 | -0.95 | 0.3666 | -0.30 | [-8.730, +3.564] |
| ppo300k-single vs ppo600k-multi | mean_waiting | 0.237 vs 0.349 | -0.112 | -15.41 | 0.0001 | -6.89 | [-0.132, -0.092] |
| ppo300k-single vs ppo600k-multi | mean_queue | 9.470 vs 11.492 | -2.023 | -9.06 | 0.0008 | -4.05 | [-2.643, -1.403] |
| ppo300k-single vs ppo600k-multi | throughput | 7527.133 vs 7528.300 | -1.167 | -0.77 | 0.4844 | -0.34 | [-5.375, +3.041] |
| ppo300k-single vs ppo600k-multi | mean_waiting | 1.486 vs 1.301 | +0.185 | 6.55 | 0.0028 | 2.93 | [+0.106, +0.263] |
| ppo300k-single vs ppo600k-multi | mean_queue | 145.467 vs 111.106 | +34.361 | 6.37 | 0.0031 | 2.85 | [+19.380, +49.341] |
| ppo300k-single vs ppo600k-multi | throughput | 10245.933 vs 10785.500 | -539.567 | -8.50 | 0.0011 | -3.80 | [-715.891, -363.242] |

### Table A1. Per-model means on the training demand (spread across training seeds)

| model | method | runs | avg waiting (s) | avg halting | avg speed (m/s) | throughput |
|---|---|---|---|---|---|---|
| ppo_4x4_600000_s1_multi | ppo600k-multi | 10 | 0.594 ± 0.012 | 24.0 ± 0.5 | 9.39 ± 0.06 | 9388 |
| ppo_4x4_600000_s2_multi | ppo600k-multi | 10 | 0.476 ± 0.017 | 23.0 ± 0.8 | 9.34 ± 0.06 | 9385 |
| ppo_4x4_600000_s1 | ppo600k-single | 10 | 0.460 ± 0.023 | 21.8 ± 0.8 | 9.47 ± 0.08 | 9389 |
| ppo_4x4_600000_s2 | ppo600k-single | 10 | 0.464 ± 0.014 | 22.4 ± 0.6 | 9.40 ± 0.04 | 9386 |
| ppo_4x4_300000_s1 | ppo300k-single | 10 | 0.412 ± 0.021 | 21.5 ± 1.1 | 9.45 ± 0.06 | 9385 |
| ppo_4x4_300000_s2 | ppo300k-single | 10 | 0.415 ± 0.036 | 21.6 ± 2.0 | 9.43 ± 0.15 | 9385 |
| ppo_4x4_300000 | ppo300k-single | 10 | 0.403 ± 0.017 | 21.0 ± 0.9 | 9.47 ± 0.06 | 9382 |

Q-learning is a single Q-table: its rows in Table 1 are the evaluation seeds, not training runs.

