#!/usr/bin/env python3
"""Render the animated GIF headers for the Adaptive Traffic Signal repository.

Usage:  python make_gifs.py [output_dir]
Everything is drawn with Pillow at 2x and downscaled (anti-aliased), then quantised
with one shared palette per GIF so nothing flickers.
"""
import math, random, sys, os
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
os.makedirs(OUT, exist_ok=True)

# ---------- identity ----------
NAVY = (11, 18, 32)
NAVY2 = (17, 27, 46)
GRIDC = (24, 36, 58)
ROAD = (30, 43, 68)
ROAD_EDGE = (42, 58, 90)
TEXT = (229, 231, 235)
MUTED = (148, 163, 184)
GREEN = (32, 228, 154)
AMBER = (251, 175, 33)
RED = (239, 68, 68)
BLUE = (56, 189, 248)
SLATE = (100, 116, 139)
S = 2  # supersampling

F_BOLD = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
F_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
F_REG = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
F_MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
for p in (F_BOLD, F_SEMI, F_REG, F_MED):
    assert os.path.exists(p), p


def font(path, size):
    return ImageFont.truetype(path, int(size * S))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0, min(1, t))
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def seg(t, a, b):
    """progress of t inside [a,b] clipped to 0..1"""
    return max(0.0, min(1.0, (t - a) / (b - a))) if b > a else float(t >= a)


def phase_color(p):
    """traffic-light colour for cycle position p in [0,1)."""
    p %= 1.0
    if p < 0.48:
        return GREEN
    if p < 0.58:
        return AMBER
    return RED


# ---------- canvas helpers ----------
def base_canvas(w, h):
    img = Image.new("RGB", (w * S, h * S), NAVY)
    d = ImageDraw.Draw(img)
    step = 20 * S
    for x in range(0, w * S, step):
        d.line([(x, 0), (x, h * S)], fill=GRIDC, width=1)
    for y in range(0, h * S, step):
        d.line([(0, y), (w * S, y)], fill=GRIDC, width=1)
    # soft left-to-right darkening so the text side stays calm
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for x in range(0, int(w * S * 0.62), 4):
        a = int(150 * (1 - x / (w * S * 0.62)))
        od.rectangle([x, 0, x + 4, h * S], fill=NAVY + (a,))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    # top accent hairline
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w * S, 3], fill=GREEN)
    return img


def rrect(d, box, r, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=r * S, fill=fill, outline=outline, width=width)


def circle(d, cx, cy, r, fill=None, outline=None, width=1):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill, outline=outline, width=width)


def line(d, pts, fill, width=1):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(width * S), joint="curve")


def text(d, xy, s, f, fill, anchor="la"):
    d.text((xy[0] * S, xy[1] * S), s, font=f, fill=fill, anchor=anchor)


def glow(img, cx, cy, r, color, alpha=90):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(6, 0, -1):
        rr = r * i / 6
        a = int(alpha * (1 - i / 7) * 0.55)
        od.ellipse([(cx - rr) * S, (cy - rr) * S, (cx + rr) * S, (cy + rr) * S], fill=color + (a,))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def signal_line(d, x, y, w, t, thick=3):
    """thin signal-cycle bar: green -> amber -> red, sweeping, looping."""
    rrect(d, (x, y, x + w, y + thick), thick / 2, fill=(30, 43, 68))
    p = (t * 1.0) % 1.0
    # three segments filling in order
    g = seg(p, 0.0, 0.45)
    a = seg(p, 0.45, 0.6)
    r = seg(p, 0.6, 1.0)
    wg, wa, wr = w * 0.55, w * 0.15, w * 0.30
    if g > 0:
        rrect(d, (x, y, x + wg * g, y + thick), thick / 2, fill=GREEN)
    if a > 0:
        rrect(d, (x + wg, y, x + wg + wa * a, y + thick), 0, fill=AMBER)
    if r > 0:
        rrect(d, (x + wg + wa, y, x + wg + wa + wr * r, y + thick), thick / 2, fill=RED)


def finish(frames, name, fps, loop_fade=True):
    """downscale, quantise with one shared palette, save."""
    small = [f.resize((f.width // S, f.height // S), Image.LANCZOS) for f in frames]
    # build a shared palette from a montage of sample frames
    n = len(small)
    sample = [small[i] for i in range(0, n, max(1, n // 8))]
    w, h = small[0].size
    sw_cols = [GREEN, AMBER, RED, BLUE, SLATE, TEXT, MUTED, NAVY, NAVY2, ROAD, ROAD_EDGE, (236, 240, 246)]
    mont = Image.new("RGB", (w, h * len(sample) + 24 * len(sw_cols)))
    for i, s_ in enumerate(sample):
        mont.paste(s_, (0, i * h))
    md = ImageDraw.Draw(mont)
    for i, c in enumerate(sw_cols):
        md.rectangle([0, h * len(sample) + 24 * i, w, h * len(sample) + 24 * i + 23], fill=c)
    pal = mont.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in small]
    path = os.path.join(OUT, name)
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / fps), loop=0,
              optimize=True, disposal=1)
    kb = os.path.getsize(path) / 1024
    print(f"{name:32s} {len(q):3d} frames  {w}x{h}  {kb:7.0f} KB")
    return path, small[0]


# ---------- reusable scene parts ----------
def road_grid(d, x0, y0, dx, dy, nx, ny, ext=26, w=7):
    """roads through an nx x ny set of junctions; returns junction centres."""
    xs = [x0 + i * dx for i in range(nx)]
    ys = [y0 + j * dy for j in range(ny)]
    for x in xs:
        rrect(d, (x - w / 2, ys[0] - ext, x + w / 2, ys[-1] + ext), 1, fill=ROAD, outline=ROAD_EDGE)
    for y in ys:
        rrect(d, (xs[0] - ext, y - w / 2, xs[-1] + ext, y + w / 2), 1, fill=ROAD, outline=ROAD_EDGE)
    return xs, ys


def draw_lights(d, xs, ys, t, period=1.0, w=7):
    """one lamp per junction; adjacent junctions are staggered."""
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            p = t / period + (i * 0.17 + j * 0.23)
            col = phase_color(p)
            circle(d, x, y, w * 0.95, fill=NAVY, outline=ROAD_EDGE)
            circle(d, x, y, w * 0.62, fill=col)


def cars(d, xs, ys, t, ext, seed=3, per_road=2, speed_cycles=1, size=(7, 3.6)):
    """cars with constant speed on a wrap-around loop; exactly periodic in t."""
    rnd = random.Random(seed)
    palette = [BLUE, (226, 232, 240), AMBER, (148, 163, 184), (125, 211, 252)]
    # horizontal roads
    x_min, x_max = xs[0] - ext, xs[-1] + ext
    L = x_max - x_min
    for j, y in enumerate(ys):
        for k in range(per_road):
            off = rnd.random()
            dirn = 1 if (j + k) % 2 == 0 else -1
            u = (off + dirn * t * speed_cycles * (1 if k == 0 else 2)) % 1.0
            cx = x_min + u * L
            lane = y + (-1.6 if dirn == 1 else 1.6)
            col = palette[rnd.randrange(len(palette))]
            rrect(d, (cx - size[0] / 2, lane - size[1] / 2, cx + size[0] / 2, lane + size[1] / 2), 1.2, fill=col)
    y_min, y_max = ys[0] - ext, ys[-1] + ext
    Lv = y_max - y_min
    for i, x in enumerate(xs):
        for k in range(per_road):
            off = rnd.random()
            dirn = 1 if (i + k) % 2 == 1 else -1
            u = (off + dirn * t * speed_cycles * (1 if k == 0 else 2)) % 1.0
            cy = y_min + u * Lv
            lane = x + (1.6 if dirn == 1 else -1.6)
            col = palette[rnd.randrange(len(palette))]
            rrect(d, (lane - size[1] / 2, cy - size[0] / 2, lane + size[1] / 2, cy + size[0] / 2), 1.2, fill=col)


def title_block(d, w, h, title, sub, t, typing=False, big=False):
    ft = font(F_BOLD, 34 if big else 26)
    fs = font(F_REG, 15 if big else 13)
    x = 42
    ty = h * 0.30 if big else h * 0.26
    shown = title
    cursor = False
    if typing:
        n = int(len(title) * ease(seg(t, 0.04, 0.42)))
        shown = title[:n]
        cursor = (t < 0.5) or (int(t * 12) % 2 == 0)
    text(d, (x, ty), shown, ft, TEXT)
    if cursor:
        tw = d.textlength(shown, font=ft) / S
        rrect(d, (x + tw + 4, ty + (4 if big else 3), x + tw + 7, ty + (38 if big else 30)), 1, fill=GREEN)
    # subtitle fades in
    sa = ease(seg(t, 0.40, 0.52)) if typing else 1.0
    text(d, (x, ty + (56 if big else 44)), sub, fs, mix(NAVY, MUTED, sa))
    signal_line(d, x, ty + (86 if big else 68), 150 if big else 120, t * 1.0 if not typing else (t * 2) % 1.0, thick=3)


def scene_layer(img, draw_fn, fade):
    """draw the right-hand scene on a transparent layer and fade it in/out."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    draw_fn(od)
    if fade < 1.0:
        a = ov.getchannel("A").point(lambda v: int(v * fade))
        ov.putalpha(a)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def fade_factor(t, fin=0.04, fout=0.94):
    if t < fin:
        return ease(t / fin)
    if t > fout:
        return ease((1 - t) / (1 - fout))
    return 1.0


# =====================================================================
#  MAIN BANNER  1000 x 260
# =====================================================================
def make_main():
    W, H, N, FPS = 1000, 260, 84, 14
    frames = []
    for n in range(N):
        t = n / N
        img = base_canvas(W, H)
        d = ImageDraw.Draw(img)
        title_block(d, W, H, "Adaptive Traffic Signal Control",
                    "Q-learning vs PPO on a 16-junction SUMO grid", t, typing=True, big=True)
        # scene
        xs0, ys0, dx, dy = 640, 52, 96, 52

        def scene(od):
            xs, ys = road_grid(od, xs0, ys0, dx, dy, 4, 4, ext=30, w=8)
            cars(od, xs, ys, t, 30, seed=7, per_road=3, speed_cycles=1, size=(11, 5.2))
            draw_lights(od, xs, ys, t * 2, period=1.0, w=8)
        img = scene_layer(img, lambda od: scene(od), 1.0)
        # tiny legend chips under the grid
        d = ImageDraw.Draw(img)
        chips = [("Fixed-time", SLATE), ("Q-learning", AMBER), ("PPO", GREEN)]
        cx = 42
        for lab, col in chips:
            fc = font(F_MED, 11)
            tw = d.textlength(lab, font=fc) / S
            rrect(d, (cx, 214, cx + tw + 26, 234), 10, outline=col, width=2)
            circle(d, cx + 11, 224, 3, fill=col)
            text(d, (cx + 19, 224), lab, fc, TEXT, anchor="lm")
            cx += tw + 38
        # fade whole thing out/in at loop point
        f = fade_factor(t, 0.0, 0.95)
        if f < 1.0:
            img = Image.blend(base_canvas(W, H), img, f)
        frames.append(img)
    finish(frames, "header_main.gif", FPS)


# =====================================================================
#  FOLDER BANNERS  800 x 140
# =====================================================================
W2, H2, N2, FPS2 = 800, 140, 60, 15


def folder_banner(name, title, sub, scene_fn):
    frames = []
    for n in range(N2):
        t = n / N2
        img = base_canvas(W2, H2)
        d = ImageDraw.Draw(img)
        title_block(d, W2, H2, title, sub, t)
        fade = fade_factor(t, 0.05, 0.93)
        img = scene_layer(img, lambda od: scene_fn(od, t), fade)
        frames.append(img)
    return finish(frames, f"header_{name}.gif", FPS2)


SC_X0, SC_X1 = 430, 770  # scene area


def sc_qlearning(d, t):
    rnd = random.Random(11)
    rows, cols = 5, 4
    cw, ch = 34, 17
    x0, y0 = SC_X0, 26
    f = font(F_MED, 9)
    text(d, (x0, 14), "Q-table", f, MUTED, anchor="lm")
    order = list(range(rows * cols))
    rnd.shuffle(order)
    vals = [rnd.random() for _ in order]
    for k in range(rows * cols):
        r, c = divmod(k, cols)
        when = 0.05 + 0.6 * order.index(k) / (rows * cols)
        a = ease(seg(t, when, when + 0.08))
        cell = (x0 + c * (cw + 3), y0 + r * (ch + 3), x0 + c * (cw + 3) + cw, y0 + r * (ch + 3) + ch)
        rrect(d, cell, 3, fill=NAVY2, outline=ROAD_EDGE)
        if a > 0:
            col = mix(NAVY2, GREEN if vals[k] > 0.45 else BLUE, 0.25 + 0.75 * vals[k] * a)
            rrect(d, cell, 3, fill=col)
    # epsilon curve
    cx0, cy0, cw2, ch2 = 600, 30, 160, 82
    text(d, (cx0, 14), "epsilon", f, MUTED, anchor="lm")
    rrect(d, (cx0, cy0, cx0 + cw2, cy0 + ch2), 4, outline=ROAD_EDGE)
    pts = []
    K = 60
    for k in range(K + 1):
        u = k / K
        e = 0.899 * math.exp(-4.2 * u) + 0.014
        pts.append((cx0 + u * cw2, cy0 + 4 + (1 - e / 0.9) * (ch2 - 8)))
    prog = ease(seg(t, 0.05, 0.75))
    m = max(2, int(len(pts) * prog))
    line(d, pts[:m], BLUE, 2.2)
    px, py = pts[m - 1]
    circle(d, px, py, 3.4, fill=AMBER)
    text(d, (cx0 + 4, cy0 + ch2 + 10), "0.899", f, MUTED, anchor="lm")
    text(d, (cx0 + cw2, cy0 + ch2 + 10), "0.014", f, GREEN, anchor="rm")


def sc_ppo(d, t):
    # 16 lights -> shared network node
    ox, oy, g = SC_X0 + 6, 26, 21
    pts = []
    for j in range(4):
        for i in range(4):
            x, y = ox + i * g, oy + j * g
            pts.append((x, y))
            col = phase_color(t * 2 + i * 0.17 + j * 0.23)
            circle(d, x, y, 6, fill=NAVY, outline=ROAD_EDGE)
            circle(d, x, y, 3.6, fill=col)
    nx, ny = 640, 68
    for k, (x, y) in enumerate(pts):
        line(d, [(x + 7, y), (nx - 28, ny)], (36, 52, 82), 0.8)
        # travelling pulse
        u = (t * 2 + k * 0.061) % 1.0
        if u < 0.8:
            q = u / 0.8
            px = lerp(x + 7, nx - 28, q)
            py = lerp(y, ny, q)
            circle(d, px, py, 1.8, fill=GREEN)
    # network node
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)
    circle(d, nx, ny, 26 + 3 * pulse, outline=(32, 228, 154), width=1)
    circle(d, nx, ny, 22, fill=NAVY2, outline=GREEN, width=2)
    f = font(F_SEMI, 10)
    text(d, (nx, ny - 1), "PPO", f, GREEN, anchor="mm")
    # output arrow
    for k in range(3):
        a = (t * 2 + k / 3) % 1.0
        ax = nx + 32 + a * 50
        circle(d, ax, ny, 2.2, fill=mix(NAVY, AMBER, 1 - a))
    f2 = font(F_MED, 9)
    text(d, (nx + 84, ny), "next phase", f2, MUTED, anchor="lm")
    text(d, (nx, ny + 38), "one policy, 16 junctions", f2, MUTED, anchor="mm")


def sc_comparison(d, t):
    labels = ["Fixed", "Cyclic 10 s", "Q-learn", "PPO"]
    heights = [124.3, 35.1, 32.6, 21.4]   # stopped vehicles (real, from the results table)
    errs = [0.3, 0.8, 1.3, 1.4]
    cols = [SLATE, BLUE, AMBER, GREEN]
    base_y, top = 108, 34
    bw, gap = 46, 26
    x0 = SC_X0 + 10
    f = font(F_MED, 9)
    line(d, [(x0 - 6, base_y), (x0 + 4 * bw + 3 * gap + 6, base_y)], ROAD_EDGE, 1)
    for k in range(4):
        grow = ease(seg(t, 0.05 + k * 0.1, 0.45 + k * 0.1))
        hh = (heights[k] / 124.3) * (base_y - top) * grow
        x = x0 + k * (bw + gap)
        rrect(d, (x, base_y - hh, x + bw, base_y), 3, fill=cols[k])
        if grow > 0.95:
            e = (errs[k] / 124.3) * (base_y - top) * 6
            cxm = x + bw / 2
            line(d, [(cxm, base_y - hh - e), (cxm, base_y - hh + e)], TEXT, 1)
            line(d, [(cxm - 4, base_y - hh - e), (cxm + 4, base_y - hh - e)], TEXT, 1)
            line(d, [(cxm - 4, base_y - hh + e), (cxm + 4, base_y - hh + e)], TEXT, 1)
        text(d, (x + bw / 2, base_y + 12), labels[k], f, MUTED, anchor="mm")
    # p-value badge pops in
    pop = ease(seg(t, 0.62, 0.72))
    if pop > 0:
        s = 0.6 + 0.4 * pop
        bx, by = x0 + 3 * (bw + gap) - 62, 40
        w_, h_ = 110 * s, 26 * s
        rrect(d, (bx - 6, by, bx - 6 + w_, by + h_), 13 * s, fill=NAVY2, outline=GREEN, width=2)
        text(d, (bx - 6 + w_ / 2, by + h_ / 2), "p = 0.021", font(F_SEMI, max(6, round(13 * s))), GREEN, anchor="mm")
        text(d, (bx - 6 + w_ / 2, by + h_ + 11), "PPO vs cyclic 10 s", font(F_REG, 9), MUTED, anchor="mm")
    text(d, (x0, 12), "stopped vehicles, lower is better", f, MUTED, anchor="lm")


def sc_explain(d, t):
    rnd = random.Random(5)
    feats = ["queue lane B", "density ph1 A", "phase is 1", "queue lane A"]
    f = font(F_MED, 9)
    x0, x1 = SC_X0 + 100, SC_X1 - 24
    y0, dy = 28, 25
    mid = (x0 + x1) / 2
    for r, name in enumerate(feats):
        y = y0 + r * dy
        line(d, [(x0, y), (x1, y)], (30, 43, 68), 1)
        text(d, (SC_X0 + 92, y), name, f, MUTED, anchor="rm")
        for k in range(26):
            v = max(-1.15, min(1.15, rnd.gauss(0, 0.45 + 0.1 * (3 - r))))
            tx = mid + v * (x1 - x0) * 0.40
            ty = y + rnd.uniform(-8, 8)
            sx = tx + rnd.uniform(40, 120)
            sy = ty + rnd.uniform(-40, 40)
            a = ease(seg(t, 0.04 + k * 0.008, 0.42 + k * 0.008))
            x = lerp(sx, tx, a)
            y_ = lerp(sy, ty, a)
            col = mix(BLUE, RED, (v + 1.2) / 2.4)
            circle(d, x, y_, 2.1, fill=col)
    line(d, [(mid, 18), (mid, 122)], (60, 76, 110), 1)
    text(d, (mid, 130), "impact on the PPO decision", f, MUTED, anchor="mm")


def sc_demo(d, t):
    xs, ys = road_grid(d, SC_X0 + 40, 24, 64, 30, 4, 3, ext=22, w=6)
    cars(d, xs, ys, t, 22, seed=2, per_road=3, size=(8.5, 4.2))
    draw_lights(d, xs, ys, t * 2, w=6)
    # play bar
    bx0, bx1, by = SC_X0 + 40, SC_X1 - 20, 120
    rrect(d, (bx0 - 28, by - 7, bx1, by + 7), 7, fill=NAVY2, outline=ROAD_EDGE)
    d.polygon([((bx0 - 20) * S, (by - 4) * S), ((bx0 - 20) * S, (by + 4) * S), ((bx0 - 13) * S, by * S)], fill=GREEN)
    line(d, [(bx0, by), (bx1 - 8, by)], ROAD_EDGE, 2)
    px = bx0 + t * (bx1 - 8 - bx0)
    line(d, [(bx0, by), (px, by)], GREEN, 2)
    circle(d, px, by, 3.6, fill=TEXT)


def sc_dashboard(d, t):
    x0 = SC_X0
    # KPI tiles with mini bars
    cols = [GREEN, BLUE, AMBER]
    rnd = random.Random(4)
    for k in range(3):
        bx = x0 + k * 62
        rrect(d, (bx, 20, bx + 56, 62), 6, fill=NAVY2, outline=ROAD_EDGE)
        for b in range(6):
            hgt = (0.35 + 0.6 * rnd.random()) * 22 * ease(seg(t, 0.05 + 0.05 * b + 0.08 * k, 0.35 + 0.05 * b + 0.08 * k))
            rrect(d, (bx + 6 + b * 8, 56 - hgt, bx + 11 + b * 8, 56), 1.5, fill=cols[k])
    # tiles on the right
    rrect(d, (x0 + 190, 20, x0 + 340, 62), 6, fill=NAVY2, outline=ROAD_EDGE)
    text(d, (x0 + 200, 31), "Overview", font(F_MED, 9), MUTED, anchor="lm")
    for k in range(4):
        rrect(d, (x0 + 200 + k * 34, 42, x0 + 228 + k * 34, 52), 3, fill=cols[k % 3] if k < 3 else GREEN)
    # line chart draws itself
    cx0, cy0, cw, ch = x0, 74, 340, 54
    rrect(d, (cx0, cy0, cx0 + cw, cy0 + ch), 6, outline=ROAD_EDGE)
    pts = []
    K = 70
    for k in range(K + 1):
        u = k / K
        y = 0.5 + 0.28 * math.sin(u * 9 + 0.6) * (1 - 0.5 * u) - 0.28 * u
        pts.append((cx0 + 6 + u * (cw - 12), cy0 + 6 + (1 - y) * (ch - 12)))
    prog = ease(seg(t, 0.1, 0.8))
    m = max(2, int(len(pts) * prog))
    line(d, pts[:m], GREEN, 2)
    circle(d, pts[m - 1][0], pts[m - 1][1], 3, fill=AMBER)


def sc_results(d, t):
    x0 = SC_X0
    rows = [("Fixed-time", SLATE), ("Cyclic 10 s", BLUE), ("Q-learning", AMBER), ("PPO (shared)", GREEN)]
    f = font(F_MED, 10)
    fh = font(F_SEMI, 9)
    for c, hname in enumerate(["controller", "waiting", "stopped", "speed"]):
        text(d, (x0 + (0 if c == 0 else 108 + (c - 1) * 70), 18), hname, fh, MUTED, anchor="lm")
    line(d, [(x0, 28), (x0 + 330, 28)], ROAD_EDGE, 1)
    for r, (lab, col) in enumerate(rows):
        a = ease(seg(t, 0.06 + r * 0.1, 0.2 + r * 0.1))
        y = 42 + r * 19
        dx = (1 - a) * 24
        c_ = mix(NAVY, col, a)
        circle(d, x0 + 4 + dx, y, 3, fill=c_)
        text(d, (x0 + 14 + dx, y), lab, f, mix(NAVY, TEXT, a), anchor="lm")
        for c in range(3):
            rrect(d, (x0 + 108 + c * 70 + dx, y - 4, x0 + 108 + c * 70 + 48 + dx, y + 4), 2, fill=mix(NAVY, (36, 52, 82), a))
    # verified stamp
    st = ease(seg(t, 0.62, 0.76))
    if st > 0:
        s = 1.4 - 0.4 * st
        cx, cy = x0 + 262, 112
        w_, h_ = 120 * s, 22 * s
        rrect(d, (cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2), 5 * s, outline=GREEN, width=2)
        text(d, (cx, cy), "SHA-256 verified", font(F_SEMI, max(6, int(9 * s))), GREEN, anchor="mm")
        text(d, (x0, 112), "run_manifest.json", font(F_REG, 9), MUTED, anchor="lm")


def sc_report(d, t):
    px, py, pw, ph = SC_X0 + 90, 14, 92, 114
    # back page (page 2)
    flip = seg(t, 0.15, 0.55)
    flip2 = seg(t, 0.55, 0.9)

    def page(x, w, lines_on=True, accent=False):
        rrect(d, (x, py, x + w, py + ph), 4, fill=(236, 240, 246))
        if w > 24 and lines_on:
            for k in range(9):
                lw = (w - 16) * (0.55 if k % 4 == 3 else 1.0)
                rrect(d, (x + 8, py + 24 + k * 10, x + 8 + lw, py + 27 + k * 10), 1, fill=(190, 198, 212))
            rrect(d, (x + 8, py + 8, x + 8 + (w - 16) * 0.5, py + 14), 2, fill=GREEN if not accent else BLUE)
    # static left stack
    rrect(d, (px - 6, py + 4, px + pw - 6, py + ph + 4), 4, fill=(60, 76, 110))
    if flip < 1:
        page(px, pw)  # page 1 visible while turning
        # page 2 beneath is implied by the stack
    else:
        page(px, pw, accent=True)
    if 0 < flip < 1:
        w = pw * (1 - ease(flip))
        rrect(d, (px, py, px + pw, py + ph), 4, fill=(215, 222, 235))
        page(px, max(2, w))
    # traffic-light accent in header band
    for k, col in enumerate([RED, AMBER, GREEN]):
        circle(d, px + pw + 26, py + 22 + k * 17, 5.5, fill=col if (int(t * 6) % 3) == (2 - k) else mix(NAVY, col, 0.25))
    text(d, (px + pw + 44, py + 56), "11 pages", font(F_MED, 10), MUTED, anchor="lm")
    text(d, (px + pw + 44, py + 72), "PDF + DOCX", font(F_MED, 10), MUTED, anchor="lm")


def sc_slides(d, t):
    sw, sh = 150, 84
    x_end = SC_X0 + 90
    f = font(F_SEMI, 10)
    n_sl = 3
    for k in range(n_sl):
        a = ease(seg(t, 0.05 + k * 0.2, 0.3 + k * 0.2))
        x = lerp(SC_X1 + 40, x_end + k * 34, a)
        y = 20 + k * 12
        rrect(d, (x, y, x + sw, y + sh), 6, fill=NAVY2, outline=[BLUE, AMBER, GREEN][k], width=2)
        rrect(d, (x + 10, y + 10, x + 10 + 60, y + 16), 2, fill=TEXT)
        for r in range(3):
            rrect(d, (x + 10, y + 26 + r * 11, x + 10 + 100 - r * 18, y + 30 + r * 11), 1.5, fill=(60, 76, 110))
        if k == 2:
            for b in range(4):
                hgt = [28, 10, 9, 6][b] * a
                rrect(d, (x + 100 + b * 11, y + sh - 8 - hgt, x + 107 + b * 11, y + sh - 8), 1.5, fill=[SLATE, BLUE, AMBER, GREEN][b])
    text(d, (SC_X0 + 6, 120), "15 slides  ·  16:9", font(F_MED, 10), MUTED, anchor="lm")


def sc_docs(d, t):
    x0, y0 = SC_X0 + 20, 20
    heads = ["Requirement", "File", "Run"]
    f = font(F_MED, 10)
    fh = font(F_SEMI, 9)
    colx = [x0, x0 + 120, x0 + 250]
    for c, hname in enumerate(heads):
        text(d, (colx[c], y0), hname, fh, MUTED, anchor="lm")
    line(d, [(x0, y0 + 10), (x0 + 300, y0 + 10)], ROAD_EDGE, 1)
    for r in range(5):
        y = y0 + 24 + r * 17
        a = ease(seg(t, 0.06 + r * 0.12, 0.2 + r * 0.12))
        rrect(d, (colx[0], y - 3, colx[0] + 90 * a, y + 3), 2, fill=(36, 52, 82))
        rrect(d, (colx[1], y - 3, colx[1] + 100 * a, y + 3), 2, fill=(36, 52, 82))
        c = ease(seg(t, 0.14 + r * 0.12, 0.26 + r * 0.12))
        if c > 0:
            cx, cy = colx[2] + 10, y
            circle(d, cx, cy, 7, outline=GREEN, width=1)
            pts = [(cx - 3.2, cy), (cx - 0.8, cy + 2.6), (cx + 3.4, cy - 2.6)]
            m = max(2, int(3 * c + 0.5))
            line(d, pts[:m], GREEN, 1.8)


# =====================================================================
#  RESULTS BARS (for the README results section)  900 x 300
# =====================================================================
def make_results_bars():
    W, H, N, FPS = 900, 300, 60, 15
    labels = ["Fixed-time", "Cyclic 10 s", "Q-learning", "PPO (shared)"]
    cols = [SLATE, BLUE, AMBER, GREEN]
    stopped = [124.3, 35.1, 32.6, 21.4]
    speed = [6.23, 7.63, 8.38, 9.45]
    frames = []
    for n in range(N):
        t = n / N
        img = Image.new("RGB", (W * S, H * S), NAVY)
        d = ImageDraw.Draw(img)
        step = 20 * S
        for x in range(0, W * S, step):
            d.line([(x, 0), (x, H * S)], fill=GRIDC, width=1)
        for y in range(0, H * S, step):
            d.line([(0, y), (W * S, y)], fill=GRIDC, width=1)
        d.rectangle([0, 0, W * S, 3], fill=GREEN)
        ft = font(F_SEMI, 13)
        fl = font(F_MED, 11)
        fv = font(F_SEMI, 12)
        panels = [("Stopped vehicles (lower is better)", stopped, 130, "{:.1f}"),
                  ("Mean speed, m/s (higher is better)", speed, 10, "{:.2f}")]
        for pi, (ttl, vals, vmax, fmt) in enumerate(panels):
            px0 = 40 + pi * 440
            text(d, (px0, 30), ttl, ft, TEXT, anchor="lm")
            base_y, top = 250, 62
            line(d, [(px0, base_y), (px0 + 380, base_y)], ROAD_EDGE, 1)
            for k in range(4):
                grow = ease(seg(t, 0.05 + k * 0.08, 0.5 + k * 0.08))
                hh = (vals[k] / vmax) * (base_y - top) * grow
                x = px0 + 10 + k * 94
                rrect(d, (x, base_y - hh, x + 62, base_y), 5, fill=cols[k])
                if grow > 0.9:
                    text(d, (x + 31, base_y - hh - 10), fmt.format(vals[k]), fv, TEXT, anchor="mm")
                text(d, (x + 31, base_y + 16), labels[k], fl, MUTED, anchor="mm")
        f = fade_factor(t, 0.03, 0.94)
        if f < 1:
            bg = Image.new("RGB", img.size, NAVY)
            img = Image.blend(bg, img, f)
        frames.append(img)
    finish(frames, "results_bars.gif", FPS)


if __name__ == "__main__":
    make_main()
    banners = [
        ("qlearning", "Q-Learning Agent", "One Q-table per junction, epsilon-greedy", sc_qlearning),
        ("ppo", "PPO: Shared Policy", "One neural policy drives all 16 junctions", sc_ppo),
        ("comparison", "Evaluation and Comparison", "Same seeds, paired tests, honest reading", sc_comparison),
        ("explainability", "SHAP Explainability", "Why the PPO policy switches the light", sc_explain),
        ("demo", "Recorded Viewer", "Replay of a real SUMO episode, no install", sc_demo),
        ("dashboard", "Results Dashboard", "React + FastAPI over the committed results", sc_dashboard),
        ("results", "Results", "Seeded re-evaluation with a run manifest", sc_results),
        ("report", "Report", "Eleven pages, PDF and editable DOCX", sc_report),
        ("slides", "Presentation", "Fifteen slides, results first", sc_slides),
        ("docs", "Docs", "Data dictionary and requirements matrix", sc_docs),
    ]
    previews = []
    for name, title, sub, fn in banners:
        _, first = folder_banner(name, title, sub, fn)
        previews.append(first)
    make_results_bars()
