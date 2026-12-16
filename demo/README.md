# Demo: local viewer for the 4×4 grid

A single-page web app that shows a **recorded real SUMO episode** of the 4×4-Lucas grid and the
**measured comparison** of the control methods. It runs offline in any modern browser and needs
no Python, no SUMO and no internet to view.

## Open it

```bash
# option 1 - just open the file
#   Windows:  start demo\index.html
#   macOS:    open demo/index.html
#   Linux:    xdg-open demo/index.html

# option 2 - serve it (recommended if the browser blocks local files)
python -m http.server 8000 --directory demo
# then open http://localhost:8000
```

Nothing else is required. The data files are already in `demo/data/`.

## What is on screen

| Tab | What it shows |
|---|---|
| **Scene** | The 16 junctions as a flat, top-down traffic schematic: road ribbons, cars as arrow-shaped marks that point where they are going, one green or red lamp at every approach. Switch between fixed-time, Q-learning and PPO; play, pause, change speed, drag the timeline, or zoom to one junction. |
| **Results** | The measured comparison table (mean ± standard deviation over seeds 100-102) and the same numbers as bars, with the metric definitions. |
| **How it works** | The environment, the state/action/reward design, the two techniques, the baselines, how the numbers were produced, and the launch commands. |

The **3D view** is a separate page, `demo/view3d.html`, linked from the top right of the 2D viewer.
It draws the same recording as a small city you can orbit, with the same colours, the same car shape
and the same signal lamps as the 2D page.

| Page | What it shows |
|---|---|
| `index.html` (default) | the 2D schematic, all three controllers, the results table, the explanations |
| `view3d.html?method=ppo` | the same recording in 3D; `method=fixed-time` or `method=q-learning` for the other controllers |

If the browser cannot start WebGL, `view3d.html` shows a captured frame of the same scene with a note
that it is a still image, and links back to the 2D viewer, which needs no WebGL.

Cameras: **Whole grid** shows all 16 junctions, **Street** stands on the road at eye height, and
**Close-up** looks at one junction. Drag to orbit, scroll to zoom.

## Continuous motion

The recorder stores one frame every **2 simulated seconds**: each car's integer id, position, heading
and speed, and each junction's active phase. Between two recorded frames the viewer follows each car
by its id along an arc that leaves the first recorded position along the first recorded heading and
arrives at the next position along its heading (`demo/replay.js`). That is why cars glide instead of
standing still and jumping: the anchors are recorded simulator state and only the in-between motion is
geometry. No car is ever given a route the simulator did not drive.

Speed: at **1×** one wall-clock second covers 4 simulated seconds, so a 1200 s episode plays in about
five minutes; 0.5×, 2× and 4× scale that. The buttons change playback speed only, never the simulation.

## Honest labelling

* The scene is a **replay of a real simulation**, not a live SUMO GUI: every vehicle position and every
  signal phase was sampled from the simulator by `record_replay.py`. The GUI itself needs a display,
  which is why the viewer replays recorded state instead.
* The numbers in the Results tab are the real measurements written by `evaluate_all.py`; nothing is
  simulated or estimated in the browser.
* The counters on the scene (waiting time per vehicle, stopped vehicles, arrived, average speed) are the
  recorded values for the frame on screen. They come from the same run and update every 5 s, which is the
  controller's decision interval, so they sit close to but not identical with the multi-seed table.
* Cars, roads and buildings are drawn larger than true scale so that traffic is legible on a 750 m grid.
  Positions, headings and signal phases are the real ones.

## Re-record the data (needs SUMO)

```bash
python demo/build_network.py                                  # road shapes + signal logic from the .net.xml
python demo/record_replay.py --method ppo        --seconds 1200 --every 2
python demo/record_replay.py --method q-learning --seconds 1200 --every 2
python demo/record_replay.py --method fixed-time --seconds 1200 --every 2
python evaluate_all.py --libsumo                              # fresh comparison CSV
python demo/build_results.py                                  # comparison CSV -> demo/data/results.js
```

`--every` is the sampling interval in simulated seconds; 2 is the value the shipped files use. The
recorder hooks SUMO's one-second step, so it samples true positions between the controller's decisions
without changing them.

Deep links used by the report and for screenshots:
`demo/index.html?method=ppo&t=600&view=closeup&pause=1` and `demo/view3d.html?method=ppo&t=600&cam=grid&pause=1`.

## Files

| File | Purpose |
|---|---|
| `index.html` | The 2D app: layout, styles, tabs. |
| `app.js` | 2D schematic renderer (roads, junction lamps, cars), controls, results tab. |
| `view3d.html` | The 3D page: three.js scene, orbit camera, same recording and same colours. |
| `replay.js` | Shared replay engine: builds per-frame lookups, interpolates each car between recordings, and holds the colour language both views use. |
| `build_network.py` | Exports road geometry and per-phase green approaches from the SUMO network. |
| `record_replay.py` | Runs a real episode with one controller and writes `data/replay_<method>.js`. |
| `build_results.py` | Converts `results/comparison_*.csv` into `data/results.js`. |
| `data/` | Generated files the page loads. |
