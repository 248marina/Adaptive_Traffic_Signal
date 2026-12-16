/* Adaptive Traffic Signal Control - local viewer, 2D schematic.
 *
 * Draws a real SUMO episode (recorded by demo/record_replay.py) as a flat,
 * top-down traffic schematic, and shows the measured comparison results.
 *
 * Nothing here invents data: every car position, signal state and number comes
 * from window.REPLAYS / window.RESULTS, which the Python scripts generate. The
 * only thing drawn between two recorded frames is the arc a car follows from
 * one recorded position to the next (see demo/replay.js).
 */
(function () {
  "use strict";

  var NET = window.NETWORK;
  var REPLAYS = window.REPLAYS || {};
  var RESULTS = window.RESULTS || null;
  var COL = window.REPLAY.COL;

  // How much simulated time one wall-clock second covers at 1x. A 1200 s
  // episode then plays in five minutes at 1x and about seventy seconds at 4x.
  var BASE_RATE = 4;

  var canvas = document.getElementById("view");
  var ctx = canvas.getContext("2d");

  var method = null;
  var state = null;          // built replay (frames, maps, times)
  var time = 0;              // current simulated second, fractional
  var playing = true;
  var speed = 1;
  var lastNow = 0;
  var DIMS = { w: 0, h: 0, dpr: 1 };

  // Camera: whole grid, or a close-up on one junction.
  var VIEW = { mode: "grid", focus: "5", scale: 1, ox: 0, oy: 0 };

  // Static geometry, built once from the exported network.
  var roads = [];            // {id, from, to, shape, width}
  var approaches = [];       // {junction, edge, x, y, ux, uy}
  var junctions = [];        // {id, x, y, incoming: []}

  var WORLD = 750;

  function buildStaticScene() {
    NET.edges.forEach(function (edge) {
      roads.push({
        id: edge.id, from: edge.from, to: edge.to,
        shape: edge.shape, lanes: edge.lanes, width: Math.max(6.4, edge.lanes * 3.2)
      });
    });
    var byId = {};
    roads.forEach(function (r) { byId[r.id] = r; });

    Object.keys(NET.lights).forEach(function (junction) {
      var node = NET.nodes[junction];
      var incoming = [];
      roads.forEach(function (road) {
        if (road.to !== junction) { return; }
        var shape = road.shape;
        var end = shape[shape.length - 1];
        var prev = shape[shape.length - 2] || end;
        var dx = end[0] - prev[0], dy = end[1] - prev[1];
        var len = Math.hypot(dx, dy) || 1;
        var ux = dx / len, uy = dy / len;
        var ap = {
          junction: junction, edge: road.id,
          x: end[0] - ux * 4.2, y: end[1] - uy * 4.2,
          ux: ux, uy: uy, width: road.width
        };
        incoming.push(ap);
        approaches.push(ap);
      });
      junctions.push({ id: junction, x: node.x, y: node.y, incoming: incoming });
    });
  }

  // ------------------------------------------------------------- projection
  function fitCamera(w, h) {
    var pad = 26;
    if (VIEW.mode === "closeup") {
      var node = NET.nodes[VIEW.focus];
      var span = window.innerWidth <= 760 ? 150 : 220;   // metres shown across the short side
      VIEW.scale = Math.min((w - pad * 2) / span, (h - pad * 2) / span);
      VIEW.ox = w / 2 - node.x * VIEW.scale;
      VIEW.oy = h / 2 + node.y * VIEW.scale;
    } else {
      VIEW.scale = Math.min((w - pad * 2) / WORLD, (h - pad * 2) / WORLD);
      VIEW.ox = w / 2 - (WORLD / 2) * VIEW.scale;
      VIEW.oy = h / 2 + (WORLD / 2) * VIEW.scale;
    }
  }

  function sx(x) { return VIEW.ox + x * VIEW.scale; }
  function sy(y) { return VIEW.oy - y * VIEW.scale; }

  function roadPx(width) { return Math.max(17, Math.min(70, width * VIEW.scale * 2.3)); }

  // ------------------------------------------------------------------ scene
  function drawGround() {
    ctx.fillStyle = COL.ground;
    ctx.fillRect(0, 0, DIMS.w, DIMS.h);
    // One soft light behind the grid so the plate sits on something.
    var g = ctx.createRadialGradient(DIMS.w * 0.5, DIMS.h * 0.45, 0,
                                     DIMS.w * 0.5, DIMS.h * 0.45, Math.max(DIMS.w, DIMS.h) * 0.72);
    g.addColorStop(0, "rgba(56,189,248,0.055)");
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, DIMS.w, DIMS.h);

    // The 750 x 750 m network sits on its own plate, so the map has an edge
    // instead of roads floating in the page.
    var x0 = sx(0), y0 = sy(WORLD), x1 = sx(WORLD), y1 = sy(0);
    ctx.beginPath();
    ctx.rect(x0, y0, x1 - x0, y1 - y0);
    ctx.fillStyle = "rgba(18,29,46,0.55)";
    ctx.fill();
    ctx.strokeStyle = "rgba(96,128,178,0.22)";
    ctx.lineWidth = Math.max(1, 1 * DIMS.dpr);
    ctx.stroke();
  }

  function drawRoads() {
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    // Two passes: a wider casing that reads as the kerb, then the asphalt.
    roads.forEach(function (road) {
      var w = roadPx(road.width);
      ctx.beginPath();
      ctx.moveTo(sx(road.shape[0][0]), sy(road.shape[0][1]));
      for (var i = 1; i < road.shape.length; i++) {
        ctx.lineTo(sx(road.shape[i][0]), sy(road.shape[i][1]));
      }
      ctx.strokeStyle = "rgba(74,96,132,0.50)";
      ctx.lineWidth = w + Math.max(3, w * 0.20);
      ctx.stroke();
      ctx.strokeStyle = COL.road;
      ctx.lineWidth = w;
      ctx.stroke();
    });
    // Lane divider, thin and quiet.
    ctx.strokeStyle = "rgba(226,236,250,0.16)";
    ctx.lineWidth = Math.max(1, 1 * DIMS.dpr);
    ctx.setLineDash([Math.max(4, 7 * VIEW.scale), Math.max(5, 9 * VIEW.scale)]);
    roads.forEach(function (road) {
      ctx.beginPath();
      ctx.moveTo(sx(road.shape[0][0]), sy(road.shape[0][1]));
      for (var i = 1; i < road.shape.length; i++) {
        ctx.lineTo(sx(road.shape[i][0]), sy(road.shape[i][1]));
      }
      ctx.stroke();
    });
    ctx.setLineDash([]);
  }

  function drawJunctions(signals) {
    junctions.forEach(function (junction) {
      var r = roadPx(6.4) * 0.78;
      ctx.beginPath();
      ctx.arc(sx(junction.x), sy(junction.y), r, 0, Math.PI * 2);
      ctx.fillStyle = COL.junction;
      ctx.fill();
    });
  }

  // One bar per incoming approach, right at the stop line: green means this
  // approach may go, red means it may not. Nothing else on the canvas uses
  // those two colours, so the signal state is never ambiguous.
  // A quiet wash of colour over the last stretch of each approach, so the
  // green and the red read from across the room before the bars are legible.
  function drawApproachWash(signals) {
    approaches.forEach(function (ap) {
      var colour = window.REPLAY.signalColour(NET, ap.junction, ap.edge, signals[ap.junction] || "");
      var w = roadPx(ap.width);
      var back = 30 * VIEW.scale;
      ctx.strokeStyle = colour === "green" ? "rgba(34,227,154,0.20)"
        : (colour === "amber" ? "rgba(255,176,32,0.16)" : "rgba(255,77,99,0.13)");
      ctx.lineWidth = w * 0.88;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(sx(ap.x - ap.ux * back / VIEW.scale), sy(ap.y - ap.uy * back / VIEW.scale));
      ctx.lineTo(sx(ap.x), sy(ap.y));
      ctx.stroke();
    });
  }

  function drawSignals(signals, focusId) {
    // A signal head sits at the right-hand kerb of each approach, exactly where
    // a driver would look for it: one round lamp, green or red, with a glow.
    // Round lamps read as lights; bars across the road read as barriers.
    approaches.forEach(function (ap) {
      var colour = window.REPLAY.signalColour(NET, ap.junction, ap.edge, signals[ap.junction] || "");
      var isGreen = colour === "green";
      var w = roadPx(ap.width);
      // Offset to the right of the direction of travel, just before the junction.
      var rx = ap.uy, ry = -ap.ux;
      var off = w * 0.62;
      var cx = sx(ap.x + rx * off / VIEW.scale);
      var cy = sy(ap.y + ry * off / VIEW.scale);
      var r = Math.max(3.4, Math.min(11, w * 0.17));

      if (isGreen) {
        var glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, r * 3.2);
        glow.addColorStop(0, "rgba(34,227,154,0.55)");
        glow.addColorStop(1, "rgba(34,227,154,0)");
        ctx.beginPath(); ctx.arc(cx, cy, r * 3.2, 0, Math.PI * 2);
        ctx.fillStyle = glow; ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fillStyle = isGreen ? COL.green : (colour === "amber" ? COL.amber : COL.red);
      ctx.globalAlpha = isGreen ? 1 : 0.92;
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = "rgba(7,12,21,0.75)";
      ctx.lineWidth = Math.max(1, r * 0.28);
      ctx.stroke();
    });
  }

  function drawFocus(focusId) {
    var node = NET.nodes[focusId];
    if (!node) { return; }
    var r = roadPx(6.4) * 1.05;
    ctx.beginPath();
    ctx.arc(sx(node.x), sy(node.y), r, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(56,189,248,0.85)";
    ctx.lineWidth = Math.max(1.2, 1.6 * DIMS.dpr);
    ctx.setLineDash([5 * DIMS.dpr, 4 * DIMS.dpr]);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  function carLength() {
    return Math.max(13, Math.min(40, 4.6 * VIEW.scale * 3.1));
  }

  function drawCars(cars) {
    var L = carLength(), W = L * 0.42;
    var r = Math.min(W * 0.42, L * 0.18);
    cars.forEach(function (car) {
      ctx.globalAlpha = car.fade;
      ctx.save();
      ctx.translate(sx(car.x), sy(car.y));
      ctx.rotate(car.a);                      // 0 rad points north, like SUMO
      // Body: a rounded rectangle, so it reads as a car from above.
      ctx.beginPath();
      ctx.moveTo(-W / 2 + r, -L / 2);
      ctx.lineTo(W / 2 - r, -L / 2);
      ctx.quadraticCurveTo(W / 2, -L / 2, W / 2, -L / 2 + r);
      ctx.lineTo(W / 2, L / 2 - r);
      ctx.quadraticCurveTo(W / 2, L / 2, W / 2 - r, L / 2);
      ctx.lineTo(-W / 2 + r, L / 2);
      ctx.quadraticCurveTo(-W / 2, L / 2, -W / 2, L / 2 - r);
      ctx.lineTo(-W / 2, -L / 2 + r);
      ctx.quadraticCurveTo(-W / 2, -L / 2, -W / 2 + r, -L / 2);
      ctx.closePath();
      ctx.fillStyle = COL.car;
      ctx.fill();
      ctx.strokeStyle = "rgba(7,12,21,0.7)";
      ctx.lineWidth = Math.max(0.8, L * 0.05);
      ctx.stroke();
      // Windscreen at the front and a rear window: the roof between them is
      // what makes a car read as a car and not as an arrow.
      ctx.fillStyle = "rgba(20,32,48,0.9)";
      ctx.beginPath();
      ctx.moveTo(-W * 0.34, -L * 0.30);
      ctx.lineTo(W * 0.34, -L * 0.30);
      ctx.lineTo(W * 0.28, -L * 0.12);
      ctx.lineTo(-W * 0.28, -L * 0.12);
      ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(-W * 0.28, L * 0.30);
      ctx.lineTo(W * 0.28, L * 0.30);
      ctx.lineTo(W * 0.32, L * 0.40);
      ctx.lineTo(-W * 0.32, L * 0.40);
      ctx.closePath();
      ctx.fill();
      // Brake lights when the car is stopped.
      if (car.s < 0.12) {
        ctx.fillStyle = COL.brake;
        ctx.fillRect(-W * 0.48, L * 0.44, W * 0.26, Math.max(1, L * 0.07));
        ctx.fillRect(W * 0.22, L * 0.44, W * 0.26, Math.max(1, L * 0.07));
      }
      ctx.restore();
      ctx.globalAlpha = 1;
    });
  }

  // ------------------------------------------------------------------- HUD
  var hudTime = document.getElementById("hud-time");
  var hudWait = document.getElementById("hud-waiting");
  var hudQueue = document.getElementById("hud-queue");
  var hudArrived = document.getElementById("hud-arrived");
  var hudSpeed = document.getElementById("hud-speed");
  var hudFocus = document.getElementById("hud-focus");
  var scrub = document.getElementById("scrub");
  var spark = document.getElementById("spark");

  function updateHud(snapshot) {
    var m = snapshot.metrics;
    hudTime.textContent = Math.round(snapshot.time) + " s";
    hudWait.textContent = m.waiting.toFixed(2) + " s";
    hudQueue.textContent = m.queue;
    hudArrived.textContent = m.arrived;
    hudSpeed.textContent = m.speed.toFixed(2) + " m/s";
    document.getElementById("hud-waiting-2").textContent = m.waiting.toFixed(2) + " s";
    document.getElementById("hud-queue-2").textContent = m.queue;
    if (hudFocus) {
      var state = snapshot.signals[VIEW.focus] || "";
      var greens = window.REPLAY.greenEdges(NET, VIEW.focus, state);
      var label = greens.length
        ? greens.map(function (edge) {
            var road = null;
            for (var i = 0; i < roads.length; i++) { if (roads[i].id === edge) { road = roads[i]; break; } }
            return road ? window.REPLAY.approachLabel(NET, road) : edge;
          }).join(" + ")
        : "all red";
      hudFocus.textContent = "J" + VIEW.focus + " green " + label;
    }
    if (state) { scrub.value = String(Math.round(snapshot.time)); }
    drawSparkline(snapshot.time);
  }

  function drawSparkline(now) {
    if (!state) { return; }
    var w = spark.width, h = spark.height;
    var c = spark.getContext("2d");
    c.clearRect(0, 0, w, h);
    var frames = state.frames;
    var max = 0;
    for (var i = 0; i < frames.length; i++) { max = Math.max(max, frames[i].m.waiting); }
    max = max || 1;
    c.beginPath();
    for (var j = 0; j < frames.length; j++) {
      var x = (j / (frames.length - 1)) * w;
      var y = h - (frames[j].m.waiting / max) * (h - 6) - 3;
      if (j === 0) { c.moveTo(x, y); } else { c.lineTo(x, y); }
    }
    c.strokeStyle = "rgba(56,189,248,0.75)";
    c.lineWidth = 1.5;
    c.stroke();
    var mx = ((now - state.start) / Math.max(1, state.end - state.start)) * w;
    var mi = window.REPLAY.indexAt(state, now);
    var my = h - (frames[mi].m.waiting / max) * (h - 6) - 3;
    c.beginPath();
    c.arc(mx, my, 2.8, 0, Math.PI * 2);
    c.fillStyle = COL.green;
    c.fill();
  }

  // ------------------------------------------------------------- animation
  function drawFrame() {
    if (!state) { return; }
    var snapshot = window.REPLAY.sample(state, time);
    drawGround();
    drawRoads();
    drawJunctions(snapshot.signals);
    drawApproachWash(snapshot.signals);
    drawSignals(snapshot.signals, VIEW.focus);
    drawFocus(VIEW.focus);
    drawCars(snapshot.cars);
    updateHud(snapshot);
  }

  function loop(now) {
    var rect = canvas.getBoundingClientRect();
    if (Math.round(rect.width) !== DIMS.w) { resize(); }
    if (!lastNow) { lastNow = now; }
    var dt = Math.min(0.1, (now - lastNow) / 1000);
    lastNow = now;
    if (playing && state) {
      time += dt * BASE_RATE * speed;
      if (time >= state.end) { time = state.end; playing = false; updatePlayButton(); }
    }
    drawFrame();
    requestAnimationFrame(loop);
  }

  function updatePlayButton() {
    document.getElementById("play").textContent = playing ? "❚❚  Pause" : "▶  Play";
  }

  // --------------------------------------------------------------- controls
  function selectMethod(name) {
    if (!REPLAYS[name]) { return; }
    method = name;
    state = window.REPLAY.build(REPLAYS[name]);
    time = state.start;
    playing = true;
    updatePlayButton();
    Array.prototype.forEach.call(document.querySelectorAll("[data-method]"), function (button) {
      button.classList.toggle("active", button.getAttribute("data-method") === name);
    });
    var info = REPLAYS[name];
    document.getElementById("replay-note").textContent =
      "Real SUMO replay · " + info.method + " · network " + info.network + " · seed " + info.seed +
      " · " + info.seconds + " s episode · recorded every " + info.every +
      " s, motion interpolated between recordings";
    scrub.min = String(state.start);
    scrub.max = String(state.end);
    scrub.step = "1";
    resize();
  }

  function wireControls() {
    document.getElementById("play").addEventListener("click", function () {
      if (state && time >= state.end) { time = state.start; }
      playing = !playing;
      updatePlayButton();
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-speed]"), function (button) {
      button.addEventListener("click", function () {
        speed = parseFloat(button.getAttribute("data-speed"));
        Array.prototype.forEach.call(document.querySelectorAll("[data-speed]"), function (b) {
          b.classList.toggle("active", b === button);
        });
        var label = document.getElementById("speed-note");
        if (label) { label.textContent = (BASE_RATE * speed) + "× real time"; }
      });
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-method]"), function (button) {
      button.addEventListener("click", function () { selectMethod(button.getAttribute("data-method")); });
    });
    scrub.addEventListener("input", function () {
      if (!state) { return; }
      time = parseFloat(scrub.value);
      playing = false;
      updatePlayButton();
      drawFrame();
    });
    document.addEventListener("keydown", function (event) {
      if (event.code === "Space" && event.target === document.body) {
        event.preventDefault();
        document.getElementById("play").click();
      }
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-view]"), function (button) {
      button.addEventListener("click", function () {
        VIEW.mode = button.getAttribute("data-view");
        Array.prototype.forEach.call(document.querySelectorAll("[data-view]"), function (b) {
          b.classList.toggle("active", b === button);
        });
        resize();
        drawFrame();
      });
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-tab]"), function (button) {
      button.addEventListener("click", function () {
        var target = button.getAttribute("data-tab");
        Array.prototype.forEach.call(document.querySelectorAll("[data-tab]"), function (b) {
          b.classList.toggle("active", b === button);
        });
        Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (panel) {
          panel.classList.toggle("shown", panel.id === target);
        });
        if (target === "results") { drawResultBars(); }
      });
    });
  }

  // ---------------------------------------------------------------- results
  var metric = "mean_waiting";

  function drawResultBars() {
    if (!RESULTS) { return; }
    var host = document.getElementById("bars");
    host.innerHTML = "";
    var values = RESULTS.methods.map(function (m) { return m[metric]; });
    var max = Math.max.apply(null, values) || 1;
    RESULTS.methods.forEach(function (m) {
      var row = document.createElement("div");
      row.className = "bar-row";
      var label = document.createElement("div");
      label.className = "bar-label";
      label.textContent = prettyName(m.method);
      var track = document.createElement("div");
      track.className = "bar-track";
      var fill = document.createElement("div");
      fill.className = "bar-fill";
      fill.style.width = Math.max(2, (m[metric] / max) * 100) + "%";
      fill.style.background = methodColor(m.method);
      var value = document.createElement("span");
      value.className = "bar-value";
      var std = metric === "mean_waiting" ? m.std_waiting : (metric === "mean_queue" ? m.std_queue : null);
      value.textContent = m[metric].toFixed(metric === "mean_throughput" ? 0 : 2) +
        (std !== null ? " ± " + std.toFixed(2) : "");
      track.appendChild(fill);
      row.appendChild(label);
      row.appendChild(track);
      row.appendChild(value);
      host.appendChild(row);
    });
  }

  function prettyName(name) {
    if (name === "fixed-time") { return "Fixed-time"; }
    if (name === "cyclic-10s") { return "Cyclic 10 s"; }
    if (name === "q-learning") { return "Q-learning"; }
    if (name === "ppo") { return "PPO (shared)"; }
    return name;
  }

  function methodColor(name) {
    if (name === "fixed-time") { return "#64748B"; }
    if (name === "cyclic-10s") { return "#38BDF8"; }
    if (name === "q-learning") { return "#FFB020"; }
    return "#22E39A";
  }

  function buildResultsTable() {
    if (!RESULTS) { return; }
    var body = document.getElementById("result-rows");
    body.innerHTML = "";
    RESULTS.methods.forEach(function (m) {
      var tr = document.createElement("tr");
      tr.innerHTML =
        "<td><span class='dot' style='background:" + methodColor(m.method) + "'></span>" +
        prettyName(m.method) + "</td>" +
        "<td>" + m.mean_waiting.toFixed(3) + " ± " + m.std_waiting.toFixed(3) + "</td>" +
        "<td>" + m.mean_queue.toFixed(1) + " ± " + m.std_queue.toFixed(1) + "</td>" +
        "<td>" + m.mean_speed.toFixed(2) + "</td>" +
        "<td>" + m.mean_throughput.toFixed(0) + "</td>";
      body.appendChild(tr);
    });
    document.getElementById("results-meta").textContent =
      RESULTS.source + " · network " + RESULTS.network + " · " + RESULTS.seconds + " s episodes · seeds " +
      RESULTS.seeds.join(", ");
    var defs = document.getElementById("metric-defs");
    defs.innerHTML = "";
    Object.keys(RESULTS.metrics).forEach(function (key) {
      var li = document.createElement("li");
      li.innerHTML = "<code>" + key + "</code> " + RESULTS.metrics[key];
      defs.appendChild(li);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-metric]"), function (button) {
      button.addEventListener("click", function () {
        metric = button.getAttribute("data-metric");
        Array.prototype.forEach.call(document.querySelectorAll("[data-metric]"), function (b) {
          b.classList.toggle("active", b === button);
        });
        drawResultBars();
      });
    });
  }

  // ------------------------------------------------------------------ setup
  function resize() {
    var ratio = window.devicePixelRatio || 1;
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(300, Math.round(rect.width));
    var h = Math.max(240, Math.round(rect.height));
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    DIMS.w = w; DIMS.h = h; DIMS.dpr = ratio;
    fitCamera(w, h);
  }

  function init() {
    buildStaticScene();
    wireControls();
    buildResultsTable();
    resize();
    window.addEventListener("resize", function () { resize(); drawFrame(); });

    var params = new URLSearchParams(window.location.search);
    var first = REPLAYS["ppo"] ? "ppo" : Object.keys(REPLAYS)[0];
    if (params.get("method") && REPLAYS[params.get("method")]) { first = params.get("method"); }
    if (params.get("focus") && NET.lights[params.get("focus")]) { VIEW.focus = params.get("focus"); }
    if (first) { selectMethod(first); }

    // Deep links used by the report and for screenshots:
    //   ?t=600        jump to that simulated second
    //   ?pause=1      hold still on it
    //   ?view=closeup show one junction
    var wanted = params.get("t");
    if (wanted && state) {
      time = Math.max(state.start, Math.min(state.end, parseFloat(wanted)));
      playing = false;
      updatePlayButton();
    }
    if (params.get("pause") === "1") { playing = false; updatePlayButton(); }
    // On a phone the whole grid is a square of specks, so open on the framing
    // that is readable and let him zoom out if he wants the overview.
    if (params.get("view") === "closeup" || (!params.get("view") && window.innerWidth <= 760)) {
      var closeButton = document.querySelector('[data-view="closeup"]');
      if (closeButton) { closeButton.click(); }
    }
    if (params.get("tab")) {
      var tabButton = document.querySelector('[data-tab="' + params.get("tab") + '"]');
      if (tabButton) { tabButton.click(); }
    }
    requestAnimationFrame(loop);
  }

  window.addEventListener("error", function (event) {
    var box = document.getElementById("err");
    if (box) { box.textContent = "JS ERROR: " + event.message + " @ " + event.lineno; }
  });
  document.addEventListener("DOMContentLoaded", init);
})();
