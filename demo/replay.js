/* Shared replay engine for the 2D schematic view and the 3D view.
 *
 * Both views draw the same recorded SUMO episode and must agree on what is
 * where at any instant, so the sampling, the interpolation between recorded
 * frames and the colour language all live here and nowhere else.
 *
 * The recording stores one frame every `every` simulated seconds. Between two
 * frames a car is followed by its integer id and its motion is rebuilt as an
 * arc that leaves the first position along the first heading and arrives at
 * the second position along the second heading. That is what stops cars from
 * standing still and then jumping: their positions in between are geometry
 * between two real recorded positions, never invented routes.
 */
window.REPLAY = (function () {
  "use strict";

  // Colour language shared by both views and by the rest of the viewer.
  var COL = {
    ground: "#070C15",
    groundLift: "#0C1524",
    road: "#2B3950",
    roadEdge: "#3E5170",
    lane: "rgba(226,236,250,0.30)",
    junction: "#354664",
    green: "#22E39A",
    red: "#FF4D63",
    amber: "#FFB020",
    cyan: "#38BDF8",
    car: "#E4EBF6",
    carNose: "#FFFFFF",
    brake: "#FF4D63",
    text: "#E8EDF5",
    muted: "rgba(232,237,245,0.55)"
  };

  var TAU = Math.PI * 2;

  function norm(a) {
    a = a % TAU;
    return a < 0 ? a + TAU : a;
  }

  function lerpAngle(a0, a1, al) {
    var d = a1 - a0;
    d = ((d + Math.PI) % TAU + TAU) % TAU - Math.PI;
    return a0 + d * al;
  }

  // Build the per-frame lookup tables once per replay.
  function build(replay) {
    var frames = replay.frames;
    var times = new Array(frames.length);
    var maps = new Array(frames.length);
    for (var i = 0; i < frames.length; i++) {
      var f = frames[i];
      times[i] = f.t;
      var m = new Map();
      for (var k = 0; k < f.v.length; k++) {
        var v = f.v[k];
        m.set(v[0], { x: v[1] / 2, y: v[2] / 2, a: (v[3] * 5) * Math.PI / 180, s: v[4] / 10 });
      }
      maps[i] = m;
    }
    return {
      meta: replay,
      frames: frames,
      times: times,
      maps: maps,
      every: replay.every || 2,
      start: times[0],
      end: times[times.length - 1]
    };
  }

  function indexAt(state, t) {
    var times = state.times;
    var lo = 0, hi = times.length - 1;
    if (t <= times[0]) { return 0; }
    if (t >= times[hi]) { return hi - 1; }
    while (lo < hi - 1) {
      var mid = (lo + hi) >> 1;
      if (times[mid] <= t) { lo = mid; } else { hi = mid; }
    }
    return lo;
  }

  // Where one car is at fraction `al` between its two recorded positions.
  function arc(p0, h0, p1, h1, al) {
    var dx = p1.x - p0.x, dy = p1.y - p0.y;
    var d = Math.hypot(dx, dy) || 1;
    var det = h0.x * h1.y - h1.x * h0.y;
    var cx, cy;
    var used = false;
    if (Math.abs(det) > 0.22) {
      var u = (dx * h1.y - h1.x * dy) / det;
      var v = (h0.x * dy - dx * h0.y) / det;
      if (u > 0 && v > 0 && u < d * 2.5 && v < d * 2.5) {
        cx = p0.x + h0.x * u;
        cy = p0.y + h0.y * u;
        used = true;
      }
    }
    if (!used) {
      // Nearly straight, or a turn too sharp to have a usable corner point:
      // pull the control point a little along each heading and average them.
      cx = (p0.x + h0.x * d * 0.45 + p1.x - h1.x * d * 0.45) / 2;
      cy = (p0.y + h0.y * d * 0.45 + p1.y - h1.y * d * 0.45) / 2;
    }
    var w0 = (1 - al) * (1 - al), w1 = 2 * (1 - al) * al, w2 = al * al;
    var x = w0 * p0.x + w1 * cx + w2 * p1.x;
    var y = w0 * p0.y + w1 * cy + w2 * p1.y;
    // Heading from the tangent, so the car points where it is going.
    var tx = 2 * (1 - al) * (cx - p0.x) + 2 * al * (p1.x - cx);
    var ty = 2 * (1 - al) * (cy - p0.y) + 2 * al * (p1.y - cy);
    var a = (Math.abs(tx) + Math.abs(ty) < 1e-6) ? h1.a : Math.atan2(tx, ty);
    return { x: x, y: y, a: a };
  }

  // Everything on screen at simulated second `t`.
  // Returns { cars, signals, frame, index, alpha, metrics }.
  function sample(state, t) {
    var i = indexAt(state, t);
    var t0 = state.times[i];
    var t1 = state.times[Math.min(i + 1, state.times.length - 1)];
    var al = t1 > t0 ? Math.max(0, Math.min(1, (t - t0) / (t1 - t0))) : 0;
    var A = state.maps[i];
    var B = state.maps[Math.min(i + 1, state.maps.length - 1)];
    var cars = [];
    // A car seen in both frames is followed along its arc. A car that only
    // appears in the newer frame is arriving at the edge of the network, and
    // one that only appears in the older frame has left; both fade instead of
    // popping in and out of existence.
    B.forEach(function (b, id) {
      var a = A.get(id);
      if (a) {
        var h0 = { x: Math.sin(a.a), y: Math.cos(a.a) };
        var h1 = { x: Math.sin(b.a), y: Math.cos(b.a) };
        var p = arc(a, { x: h0.x, y: h0.y, a: a.a }, b, { x: h1.x, y: h1.y, a: b.a }, al);
        cars.push({
          id: id, x: p.x, y: p.y, a: p.a,
          s: a.s + (b.s - a.s) * al,
          fade: 1
        });
      } else {
        cars.push({ id: id, x: b.x, y: b.y, a: b.a, s: b.s, fade: Math.min(1, al / 0.25) });
      }
    });
    A.forEach(function (a, id) {
      if (!B.has(id)) {
        cars.push({ id: id, x: a.x, y: a.y, a: a.a, s: a.s, fade: 1 - al });
      }
    });
    var frame = state.frames[i];
    return {
      cars: cars,
      signals: frame.s,
      metrics: frame.m,
      frame: frame,
      index: i,
      alpha: al,
      time: t
    };
  }

  // Direction of an incoming edge, in compass words, for the signal read-out.
  function approachLabel(net, edge) {
    var from = net.nodes[edge.from], to = net.nodes[edge.to];
    if (!from || !to) { return ""; }
    var dx = to.x - from.x, dy = to.y - from.y;
    if (Math.abs(dx) > Math.abs(dy)) { return dx > 0 ? "from west" : "from east"; }
    return dy > 0 ? "from south" : "from north";
  }

  // Which incoming roads are green at this junction, from the live red/yellow/
  // green state string the recorder stores. `links` maps a signal link index to
  // the incoming edge it belongs to.
  function greenEdges(net, junction, state) {
    var links = (net.links || {})[junction];
    if (!links || typeof state !== "string") {
      var light = net.lights[junction];
      return (light && light.phases) ? (light.phases[state] || []) : [];
    }
    var out = [];
    for (var i = 0; i < state.length; i++) {
      var ch = state.charAt(i);
      if (ch === "G" || ch === "g") {
        var edge = links[String(i)];
        if (edge && out.indexOf(edge) < 0) { out.push(edge); }
      }
    }
    return out;
  }

  // green / amber / red for one approach, so the lamp matches the real light.
  function signalColour(net, junction, edge, state) {
    var links = (net.links || {})[junction];
    if (!links || typeof state !== "string") {
      return greenEdges(net, junction, state).indexOf(edge) >= 0 ? "green" : "red";
    }
    var best = "red";
    for (var i = 0; i < state.length; i++) {
      if (links[String(i)] !== edge) { continue; }
      var ch = state.charAt(i);
      if (ch === "G" || ch === "g") { return "green"; }
      if (ch === "y" || ch === "Y") { best = "amber"; }
    }
    return best;
  }

  return {
    COL: COL,
    build: build,
    sample: sample,
    indexAt: indexAt,
    lerpAngle: lerpAngle,
    norm: norm,
    approachLabel: approachLabel,
    greenEdges: greenEdges,
    signalColour: signalColour
  };
})();
