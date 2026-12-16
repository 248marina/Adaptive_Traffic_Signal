<p align="center"><img src="../assets/header_demo.gif" width="800"></p>

<h1 align="center">Recorded Viewer</h1>

<p align="center">The offline viewer: a 2D schematic of all 16 junctions, a separate 3D city view and the measured comparison, with no Python, SUMO or internet needed.</p>

<p align="center">
  <img alt="Python 3.10 / 3.11" src="https://img.shields.io/badge/python-3.10%20%7C%203.11-3776AB?logo=python&logoColor=white">
  <img alt="SUMO 1.29" src="https://img.shields.io/badge/SUMO-1.29-0B1220">
  <img alt="verify_outputs" src="https://img.shields.io/badge/verify__outputs-ALL%20CHECKS%20PASSED-22C55E">
</p>

<p align="center"><a href="../README.md">&larr; Back to main README</a></p>

---

## What this folder does

Replays recorded episodes in the browser. `record_replay.py` steps SUMO once and stores every vehicle position, heading, speed and every junction phase, so the viewer plays back recorded state instead of simulating anything. Two tabs and a third page show the scene, the measured comparison and how the replay works.

**What it does not do.** It does not run a live simulation and it does not train anything. If you change a controller, you have to re-record the replay files before the viewer can show the new behaviour.

## Files, in run order

| File | Purpose |
|---|---|
| `build_network.py` | reads the network XML and writes the road shapes and signal logic to `data/network.js` |
| `record_replay.py` | records an episode for one method to `data/replay_<method>.js` |
| `build_results.py` | turns the comparison CSV into `data/results.js` for the Results tab |
| `index.html` | the viewer: Scene, Results and How it works tabs |
| `app.js` | rendering, interpolation between recorded frames, camera and speed controls |
| `replay.js` | the replay player and the metric readout |
| `view3d.html` | the separate 3D city view, `view3d.html?method=ppo` |
| `data/` | network, results and the three replay files |
| `vendor/` | the only third-party JavaScript the viewer needs |

## Quick start

```bash
# option 1: just open the file
#   Windows:  start demo\index.html
#   macOS:    open demo/index.html
#   Linux:    xdg-open demo/index.html

# option 2: serve it (recommended if the browser blocks local files)
python -m http.server 8000 --directory demo
# then open http://localhost:8000
```

To re-record the replays you need SUMO and the editable install:

```bash
python demo/build_network.py
python demo/record_replay.py --method ppo        --seconds 1200 --every 2
python demo/record_replay.py --method q-learning --seconds 1200 --every 2
python demo/record_replay.py --method fixed-time --seconds 1200 --every 2
python evaluate_all.py --libsumo
python demo/build_results.py
```

`build_network.py` prints `nodes 32 edges 40 traffic lights 16`. Each recording prints its frame count and file size; `build_results.py` prints the four method names it wrote.

## Outputs

`data/network.js`, `data/replay_ppo.js`, `data/replay_q_learning.js`, `data/replay_fixed_time.js` and `data/results.js`. Each replay is a few megabytes and is committed, so the viewer works from a fresh clone.

<p align="center"><img src="assets/view3d_fallback.png" width="70%"></p>

## Key findings

- The recorded PPO episode keeps waiting time low through the whole replay, and the fixed-time replay shows the queues building on the loaded approaches.
- The viewer is the fastest way to see the difference between the controllers: no install, no simulation, no network access.

## Gotchas

- Opening `index.html` directly works in most browsers, but some block local file reads. Use the `http.server` line if the page is blank.
- The replay files must match the network file. Rebuild both if you change the network.
- `record_replay.py` needs SUMO and takes about a minute per method at `--every 2`.
- The 3D view needs WebGL. When it is unavailable the page falls back to the image above.
- Camera presets are Whole grid, Street and Close-up; they change the view, not the recording.

---

**Previous in the pipeline:** [results](../results/README.md) provides the numbers the Results tab shows. Back to the [main README](../README.md).
