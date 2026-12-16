"""Generate the animated GIF headers for the repository READMEs.

One parameterised generator: every banner is drawn at 2x and downscaled with
LANCZOS, all frames share one 256-colour palette so nothing flickers, and every
animation completes a whole number of cycles over the loop so it repeats cleanly.

    python assets/make_headers.py            # all banners, written next to this script
    python assets/make_headers.py main       # just the main banner
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)

S = 2  # supersample factor

BG = (11, 18, 32)
PANEL = (17, 25, 39)
PANEL_EDGE = (30, 41, 59)
GRID_LINE = (255, 255, 255, 10)
ROAD = (36, 48, 66)
TEXT = (229, 231, 235)
SUBTLE = (148, 163, 184)
GREEN = (34, 197, 94)
AMBER = (245, 158, 11)
RED = (239, 68, 68)
CYAN = (56, 189, 248)

def _pick(*paths):
    for path in paths:
        if Path(path).exists():
            return path
    return paths[-1]


F_BOLD = _pick("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
F_REG = _pick("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def font(size, bold=True):
    return ImageFont.truetype(F_BOLD if bold else F_REG, int(size))


def canvas(w, h, grid=True):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    if grid:
        step = 40
        for x in range(0, w, step):
            d.line([(x, 0), (x, h)], fill=GRID_LINE, width=1)
        for y in range(0, h, step):
            d.line([(0, y), (w, y)], fill=GRID_LINE, width=1)
    return vignette(img)


def vignette(img, strength=0.38, bands=7):
    """Darken the corners so the flat panel reads as lit from the centre."""
    w, h = img.size
    ys = np.linspace(-1.0, 1.0, h)[:, None]
    xs = np.linspace(-1.0, 1.0, w)[None, :]
    r = np.sqrt(xs ** 2 + ys ** 2) / math.sqrt(2.0)
    band = np.floor(np.clip(r, 0, 1) ** 1.6 * bands) / bands
    factor = (1.0 - strength * band)[:, :, None]
    arr = (np.asarray(img, dtype=np.float32) * factor).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def tracked(d, xy, text, fnt, fill, tracking=0.0):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- shared parts
def draw_grid(d, x0, y0, size, phase, n=4, stagger=3, cars=None, period=48):
    """4x4 junction grid with staggered signals and moving cars."""
    cell = size / (n - 1)
    for i in range(n):
        px = x0 + i * cell
        d.rounded_rectangle([px - 13, y0 - 10, px + 13, y0 + size + 10], radius=6, fill=ROAD)
        py = y0 + i * cell
        d.rounded_rectangle([x0 - 10, py - 13, x0 + size + 10, py + 13], radius=6, fill=ROAD)
    for i in range(n):
        for j in range(n):
            cx, cy = x0 + i * cell, y0 + j * cell
            t = (phase + (i + j) * stagger) % period
            if t < period * 0.5:
                col = GREEN
            elif t < period * 0.62:
                col = AMBER
            else:
                col = RED
            d.rounded_rectangle([cx - 15, cy - 15, cx + 15, cy + 15], radius=5, fill=PANEL)
            for k, radius in ((0.16, 20), (0.30, 16)):
                d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                          fill=lerp(PANEL, col, k))
            d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=col)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                sx, sy = cx + dx * 22, cy + dy * 22
                d.line([(sx - dy * 9, sy - dx * 9), (sx + dy * 9, sy + dx * 9)],
                       fill=(226, 232, 240), width=2)
    if cars:
        for (axis, idx, offset, speed) in cars:
            pos = ((phase * speed + offset) % period) / period
            if axis == "h":
                px = x0 - 10 + pos * (size + 20)
                py = y0 + idx * cell
                d.rounded_rectangle([px - 9, py - 5, px + 9, py + 5], radius=3, fill=(203, 213, 225))
            else:
                px = x0 + idx * cell
                py = y0 - 10 + pos * (size + 20)
                d.rounded_rectangle([px - 5, py - 9, px + 5, py + 9], radius=3, fill=(203, 213, 225))


def signal_bar(d, x, y, w, h, phase, period=48):
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=(37, 50, 71))
    t = phase % period
    if t < period * 0.5:
        seg, col = (t / (period * 0.5)) * (w / 3), GREEN
    elif t < period * 0.62:
        seg, col = w / 3 + ((t - period * 0.5) / (period * 0.12)) * (w / 3), AMBER
    else:
        seg, col = 2 * w / 3 + ((t - period * 0.62) / (period * 0.38)) * (w / 3), RED
    if seg > 2:
        d.rounded_rectangle([x, y, x + max(seg, h), y + h], radius=h // 2, fill=col)


def fade_text(img, xy, text, fnt, fill, alpha):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=fnt, fill=fill + (int(255 * alpha),))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))


# ---------------------------------------------------------------- banners
def banner_main():
    W, H, N = 1000 * S, 260 * S, 48
    lines = ["Adaptive Traffic", "Signal Control"]
    sub = "Q-learning vs PPO on a 16-junction SUMO grid"
    ft, fs = font(40 * S), font(19 * S, bold=False)
    pad = 40 * S
    cars = [("h", 0, 6, 1.0), ("h", 1, 26, 1.0), ("h", 2, 12, 1.0), ("h", 3, 38, 1.0),
            ("v", 0, 18, 1.0), ("v", 1, 40, 1.0), ("v", 2, 4, 1.0), ("v", 3, 30, 1.0)]
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        draw_grid(d, 640 * S, 40 * S, 278 * S, f, cars=cars, period=N)
        if f < 10:
            a = ease(f / 10)
        elif f < N - 10:
            a = 1.0
        else:
            a = 1.0 - ease((f - (N - 10)) / 10)
        fade_text(img, (pad, 36 * S), lines[0], ft, TEXT, a)
        fade_text(img, (pad, 90 * S), lines[1], ft, TEXT, a)
        fade_text(img, (pad + 2, 158 * S), sub, fs, SUBTLE, a)
        signal_bar(d, pad, 208 * S, 420 * S, 14, f, period=N)
        frames.append(img)
    return frames, (W // S, H // S), 14


def banner_qlearning():
    W, H, N = 800 * S, 140 * S, 36
    ft = font(30 * S)
    frames = []
    cols, rows = 7, 5
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Q-Learning Agent", font=ft, fill=TEXT)
        d.text((58, 122), "one table per junction", font=font(16 * S, bold=False), fill=SUBTLE)
        # epsilon curve
        x0, y0, w, h = 40, 170, 420, 80
        pts = []
        for i in range(41):
            t = i / 40
            eps = 0.014 + (0.899 - 0.014) * math.exp(-3.2 * t)
            pts.append((x0 + t * w, y0 + h - (eps / 0.899) * h))
        d.line(pts, fill=(71, 85, 105), width=3)
        prog = min(1.0, (f % N) / (N * 0.75))
        idx = int(prog * 40)
        d.line(pts[: idx + 1], fill=CYAN, width=4)
        px, py = pts[idx]
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=CYAN)
        eps_now = 0.014 + (0.899 - 0.014) * math.exp(-3.2 * prog)
        label = "0.899" if prog < 0.02 else ("0.014" if prog > 0.97 else f"{eps_now:.3f}")
        d.text((x0 + w + 16, py - 12), label, font=font(20 * S), fill=TEXT)
        # Q-table filling
        tx, ty, cw, ch = 900, 50, 74, 40
        filled = int(min(1.0, (f / (N * 0.8))) * cols * rows)
        for r in range(rows):
            for c in range(cols):
                k = r * cols + c
                box = [tx + c * (cw + 6), ty + r * (ch + 6), tx + c * (cw + 6) + cw, ty + r * (ch + 6) + ch]
                if k < filled:
                    d.rounded_rectangle(box, radius=5, fill=lerp(PANEL, GREEN, 0.18 + 0.5 * ((k * 37) % 10) / 10))
                else:
                    d.rounded_rectangle(box, radius=5, fill=PANEL, outline=PANEL_EDGE, width=2)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_ppo():
    W, H, N = 800 * S, 140 * S, 36
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "PPO: Shared Policy", font=ft, fill=TEXT)
        d.text((58, 122), "one network, sixteen junctions", font=font(16 * S, bold=False), fill=SUBTLE)
        node_x, node_y = 1440, 140
        pulse = 1 + 0.12 * math.sin(2 * math.pi * f / N)
        for i in range(4):
            for j in range(4):
                lx, ly = 880 + i * 46, 44 + j * 46
                t = (f / N + (i + j) * 0.06) % 1.0
                d.line([(lx + 12, ly + 12), (node_x - 30 * pulse, node_y)], fill=(30, 41, 59), width=2)
                mx = lx + 12 + (node_x - 30 - lx) * t
                my = ly + 12 + (node_y - ly) * t
                d.ellipse([mx - 4, my - 4, mx + 4, my + 4], fill=lerp(GREEN, CYAN, t))
                d.ellipse([lx, ly, lx + 24, ly + 24], fill=GREEN if (i + j + f // 6) % 2 == 0 else RED)
        r = 34 * pulse
        d.ellipse([node_x - r, node_y - r, node_x + r, node_y + r], fill=lerp(PANEL, CYAN, 0.55))
        d.ellipse([node_x - r * 0.55, node_y - r * 0.55, node_x + r * 0.55, node_y + r * 0.55], fill=CYAN)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_comparison():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    bars = [(SLATE if False else (100, 116, 139), 0.95), (AMBER, 0.62), (CYAN, 0.60), (GREEN, 0.55)]
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Evaluation and Comparison", font=ft, fill=TEXT)
        d.text((58, 122), "paired tests on the same seeds", font=font(16 * S, bold=False), fill=SUBTLE)
        base_y, top_y = 244, 60
        for i, (col, frac) in enumerate(bars):
            g = ease(min(1.0, max(0.0, (f - i * 3) / 14)))
            x = 900 + i * 130
            h = (base_y - top_y) * frac * g
            d.rounded_rectangle([x, base_y - h, x + 78, base_y], radius=6, fill=col)
            if g > 0.98:
                cy = base_y - h
                d.line([(x + 39, cy - 12), (x + 39, cy + 4)], fill=(203, 213, 225), width=3)
                d.line([(x + 22, cy - 6), (x + 56, cy - 6)], fill=(203, 213, 225), width=3)
        d.line([(880, base_y + 4), (1470, base_y + 4)], fill=(71, 85, 105), width=2)
        if f > 22:
            pop = ease((f - 22) / 8)
            bw, bh = 150 * pop, 46 * pop
            cx, cy = 1290, 66
            d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=12,
                                fill=lerp(BG, GREEN, 0.22), outline=GREEN, width=2)
            if pop > 0.6:
                d.text((cx - 58, cy - 14), "p = 0.021", font=font(22 * S), fill=TEXT)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_explainability():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    rng = np.random.default_rng(7)
    pts = []
    for i in range(70):
        x = 900 + (i % 14) * 42 + rng.integers(-8, 8)
        y = 60 + 110 * math.exp(-((i % 14) - 6.5) ** 2 / 14) * rng.uniform(0.55, 1.0)
        pts.append((x, y, rng.uniform(0, 1), rng.uniform(0, 1)))
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "SHAP Explainability", font=ft, fill=TEXT)
        d.text((58, 122), "what the policy looks at", font=font(16 * S, bold=False), fill=SUBTLE)
        d.line([(890, 216), (1480, 216)], fill=(71, 85, 105), width=2)
        for (x, y, c, delay) in pts:
            t = ease(min(1.0, max(0.0, (f - delay * 10) / 16)))
            px = x + (1 - t) * (160 * (1 if c > 0.5 else -1))
            py = y + (1 - t) * 120
            col = lerp((59, 130, 246), (239, 68, 68), c)
            d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=col)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_demo():
    W, H, N = 800 * S, 140 * S, 36
    ft = font(30 * S)
    cars = [("h", 0, 4, 1.0), ("h", 1, 20, 1.0), ("h", 2, 33, 1.0),
            ("v", 0, 11, 1.0), ("v", 1, 27, 1.0), ("v", 2, 41, 1.0)]
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Recorded Viewer", font=ft, fill=TEXT)
        d.text((58, 122), "replays, no install", font=font(16 * S, bold=False), fill=SUBTLE)
        draw_grid(d, 940, 26, 300, f, cars=cars, period=N)
        d.rounded_rectangle([940, 200, 1240, 232], radius=16, fill=PANEL, outline=PANEL_EDGE, width=2)
        d.polygon([(960, 208), (960, 224), (974, 216)], fill=TEXT)
        prog = (f % N) / N
        d.rounded_rectangle([990, 214, 1224, 218], radius=2, fill=(51, 65, 85))
        d.rounded_rectangle([990, 214, 990 + 234 * prog, 218], radius=2, fill=GREEN)
        d.ellipse([986 + 234 * prog, 210, 996 + 234 * prog, 222], fill=GREEN)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_dashboard():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Results Dashboard", font=ft, fill=TEXT)
        d.text((58, 122), "React + FastAPI over the result files", font=font(16 * S, bold=False), fill=SUBTLE)
        for i in range(3):
            x = 880 + i * 150
            d.rounded_rectangle([x, 40, x + 130, 110], radius=10, fill=PANEL, outline=PANEL_EDGE, width=2)
            g = ease(min(1.0, max(0.0, (f - i * 4) / 18)))
            d.rounded_rectangle([x + 16, 92 - 40 * g, x + 40 + 12 * i, 96], radius=4, fill=[GREEN, CYAN, AMBER][i])
        x0, y0, w, h = 880, 130, 460, 90
        d.rounded_rectangle([x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10], radius=10, fill=PANEL, outline=PANEL_EDGE, width=2)
        prog = ease((f % N) / (N * 0.8))
        pts = [(x0 + (k / 40) * w, y0 + h - (0.5 + 0.42 * math.sin(k / 6.0)) * h * 0.9) for k in range(41)]
        d.line(pts[: max(2, int(prog * 40))], fill=GREEN, width=3)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_results():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Results", font=ft, fill=TEXT)
        d.text((58, 122), "measured tables and a run manifest", font=font(16 * S, bold=False), fill=SUBTLE)
        tx, ty, cw, rh = 860, 40, 300, 24
        for r in range(4):
            for c in range(3):
                box = [tx + c * (cw // 3), ty + r * rh, tx + (c + 1) * (cw // 3) - 4, ty + (r + 1) * rh - 4]
                hot = (f // 5) % 4 == r
                d.rounded_rectangle(box, radius=4, fill=lerp(PANEL, GREEN, 0.18 if hot else 0.0),
                                    outline=PANEL_EDGE, width=1)
        if f > 18:
            g = ease((f - 18) / 10)
            hx, hy = 1210, 60
            d.rounded_rectangle([hx, hy, hx + 210 * g, hy + 56], radius=8, fill=lerp(BG, AMBER, 0.16),
                                outline=AMBER, width=2)
            if g > 0.7:
                d.text((hx + 14, hy + 16), "sha256 manifest", font=font(16 * S), fill=TEXT)
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_report():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Report", font=ft, fill=TEXT)
        d.text((58, 122), "eleven pages, PDF and DOCX", font=font(16 * S, bold=False), fill=SUBTLE)
        px, py, pw, ph = 1050, 20, 220, 240
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=8, fill=(241, 245, 249))
        d.rounded_rectangle([px, py, px + pw, py + 26], radius=8, fill=lerp(BG, GREEN, 0.25))
        for i, col in enumerate((GREEN, AMBER, RED)):
            d.ellipse([px + 12 + i * 18, py + 8, px + 22 + i * 18, py + 18], fill=col)
        for i in range(9):
            d.rounded_rectangle([px + 18, py + 46 + i * 18, px + pw - 18 - (0 if i % 3 else 40), py + 52 + i * 18],
                                radius=3, fill=(203, 213, 225))
        t = ease((f % N) / (N * 0.7))
        ang = t * math.pi * 0.55
        swing = math.cos(ang)
        if swing > 0.05:
            w2 = pw * swing
            d.polygon([(px + pw, py), (px + pw + w2, py + 6), (px + pw + w2, py + ph - 6), (px + pw, py + ph)],
                      fill=(226, 232, 240), outline=(203, 213, 225))
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_slides():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Presentation", font=ft, fill=TEXT)
        d.text((58, 122), "fifteen slides, PPTX and PDF", font=font(16 * S, bold=False), fill=SUBTLE)
        for i in range(3):
            t = ease(min(1.0, max(0.0, (f - i * 6) / 14)))
            x = 880 + i * 120 - (1 - t) * 320
            y = 46 + i * 8
            d.rounded_rectangle([x, y, x + 260, y + 150], radius=8, fill=PANEL, outline=PANEL_EDGE, width=2)
            d.rounded_rectangle([x + 14, y + 14, x + 150, y + 26], radius=4, fill=lerp(PANEL, GREEN, 0.5))
            for k in range(3):
                d.rounded_rectangle([x + 14 + k * 78, y + 96, x + 78 + k * 78, y + 136], radius=4,
                                    fill=[GREEN, AMBER, CYAN][k])
        frames.append(img)
    return frames, (W // S, H // S), 15


def banner_docs():
    W, H, N = 800 * S, 140 * S, 40
    ft = font(30 * S)
    frames = []
    for f in range(N):
        img = canvas(W, H)
        d = ImageDraw.Draw(img)
        d.text((56, 40), "Docs", font=ft, fill=TEXT)
        d.text((58, 122), "data dictionary and requirements", font=font(16 * S, bold=False), fill=SUBTLE)
        d.rounded_rectangle([880, 30, 1420, 250], radius=10, fill=PANEL, outline=PANEL_EDGE, width=2)
        rows, cols = 5, 5
        ticked = int(min(1.0, (f / (N * 0.75))) * rows)
        for r in range(rows):
            for c in range(cols):
                x = 910 + c * 100
                y = 60 + r * 36
                if c == 0:
                    d.rounded_rectangle([x, y, x + 70, y + 18], radius=3, fill=(51, 65, 85))
                elif r < ticked:
                    d.line([(x, y + 9), (x + 7, y + 16), (x + 20, y + 1)], fill=GREEN, width=3)
                else:
                    d.ellipse([x + 6, y + 3, x + 14, y + 11], outline=(71, 85, 105), width=2)
        frames.append(img)
    return frames, (W // S, H // S), 15


BANNERS = {
    "main": banner_main,
    "qlearning": banner_qlearning,
    "ppo": banner_ppo,
    "comparison": banner_comparison,
    "explainability": banner_explainability,
    "demo": banner_demo,
    "dashboard": banner_dashboard,
    "results": banner_results,
    "report": banner_report,
    "slides": banner_slides,
    "docs": banner_docs,
}


def build(name):
    frames, size, fps = BANNERS[name]()
    small = [fr.resize(size, Image.LANCZOS) for fr in frames]
    # one shared palette for every frame of this banner: no flicker
    montage = Image.new("RGB", (size[0], size[1] * len(small)))
    for i, fr in enumerate(small):
        montage.paste(fr, (0, i * size[1]))
    pal = montage.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    quant = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in small]
    path = OUT / f"header_{name}.gif"
    quant[0].save(path, save_all=True, append_images=quant[1:], duration=int(1000 / fps),
                  loop=0, optimize=True, disposal=2)
    print(f"{path.name:28s} {size[0]}x{size[1]}  {len(quant)} frames  {path.stat().st_size/1024:7.1f} KB")
    return path


if __name__ == "__main__":
    wanted = sys.argv[1].split(",") if len(sys.argv) > 1 else list(BANNERS)
    for n in wanted:
        build(n)
