"""#5 Ancient runes scribbled hastily across clean parchment. The devil is in the details:
a lens drifts over the finished page and shows what the naked eye missed."""
import numpy as np
from PIL import Image, ImageDraw
from oled import W, H, downsample, finish, smoothstep

T, DUR, SS = 196, 102, 3
rng = np.random.default_rng(666)

# ---------- parchment ----------
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
fib = np.zeros_like(gx)
for _ in range(40):
    k = rng.uniform(0.02, 0.2); a = rng.uniform(-0.3, 0.3); ph = rng.uniform(0, 6.3)
    fib += np.sin(k * (gx * np.cos(a) + gy * np.sin(a) * 6) + ph)
fib = (fib - fib.mean()) / fib.std()
vign = 1 - 0.55 * ((np.abs(gx / (W * SS) - 0.5) * 2) ** 3 + (np.abs(gy / (H * SS) - 0.5) * 2) ** 3)
parch = np.clip((0.40 + 0.014 * fib) * vign, 0, 1)
# stains
for _ in range(5):
    cx, cy, r = rng.uniform(0, W * SS), rng.uniform(0, H * SS), rng.uniform(20, 60)
    parch -= 0.04 * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (r * r))

# ---------- runes ----------
SEG = {  # strokes in a 4 x 8 box
    'stem': [(0, 0), (0, 8)], 'stem_r': [(4, 0), (4, 8)],
    'diag_u': [(0, 0), (4, 3)], 'diag_d': [(0, 3), (4, 0)], 'arm_m': [(0, 4), (4, 6)],
    'arm_m2': [(0, 5), (4, 3)], 'hook': [(0, 0), (3, 2), (0, 4)], 'hook_b': [(0, 4), (3, 6), (0, 8)],
    'x': [(0, 2), (4, 6)], 'x2': [(4, 2), (0, 6)], 'top': [(0, 0), (4, 0)], 'v': [(0, 0), (2, 4), (4, 0)],
}
KEYS = list(SEG)


def make_rune():
    strokes = [SEG['stem']] if rng.random() < 0.8 else [SEG['stem_r']]
    for k in rng.choice(KEYS[2:], size=int(rng.integers(1, 3)), replace=False):
        strokes.append(SEG[k])
    return strokes


lines = []
x0s = [8, 8, 8]
for li, y in enumerate([9, 25, 41]):
    x = 8 + rng.uniform(0, 4)
    while x < W - 12:
        lines.append((x, y + rng.uniform(-1, 1), make_rune(), rng.uniform(-0.12, 0.12)))
        x += 7 + rng.uniform(0, 3.5)
        if rng.random() < 0.15:
            x += 4   # word gap

# the order strokes get drawn, with the time each starts and ends
strokes = []
for rx, ry, rune, slant in lines:
    for s in rune:
        pts = [(rx + px + slant * (8 - py) + rng.normal(0, 0.25), ry + py + rng.normal(0, 0.25)) for px, py in s]
        strokes.append(pts)
T0, T1 = 0.9, 14.0
lens_len = [sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:])) for p in strokes]
total = sum(lens_len)
gap = 0.012  # pause between strokes (fraction of a stroke time)

# ---------- hidden detail (only seen through the lens) ----------
hid = Image.new("F", (W * SS, H * SS), 0.0)
hd = ImageDraw.Draw(hid)
HX, HY, HR = 128, 28, 5.2
pent = [(HX + HR * np.sin(a), HY - HR * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 6)[:-1]]
order = [0, 2, 4, 1, 3, 0]
hd.line([(p[0] * SS, p[1] * SS) for p in [pent[i] for i in order]], fill=1.0, width=int(SS * 0.6))
hd.ellipse([(HX - HR - 1.5) * SS, (HY - HR - 1.5) * SS, (HX + HR + 1.5) * SS, (HY + HR + 1.5) * SS], outline=1.0, width=int(SS * 0.6))
hidden = np.asarray(hid, dtype=np.float32)


def ink_layer(t):
    im = Image.new("F", (W * SS, H * SS), 0.0)
    d = ImageDraw.Draw(im)
    if t <= T0:
        return np.asarray(im, np.float32), None
    budget = total * min(1.0, (t - T0) / (T1 - T0))
    pen = None
    for pts, L in zip(strokes, lens_len):
        if budget <= 0:
            break
        use = min(L, budget)
        acc, seg_pts = 0.0, [pts[0]]
        for a, b in zip(pts, pts[1:]):
            l = np.hypot(b[0] - a[0], b[1] - a[1])
            if acc + l >= use:
                u = (use - acc) / max(l, 1e-6)
                seg_pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
                break
            seg_pts.append(b)
            acc += l
        d.line([(x * SS, y * SS) for x, y in seg_pts], fill=1.0, width=int(SS * 1.1), joint="curve")
        pen = seg_pts[-1]
        budget -= L
    return np.asarray(im, np.float32), pen


frames = []
for f in range(T):
    t = f * DUR / 1000.0
    ink, pen = ink_layer(t)
    # ink sinks away at the end of the loop
    ink_a = 1 - smoothstep(18.6, 19.8, t)
    page = parch * (1 - 0.88 * ink * ink_a)
    img = page.copy()
    # quill while writing
    if pen is not None and t < T1 + 0.05:
        px, py = pen
        q = Image.new("F", (W * SS, H * SS), 0.0)
        qd = ImageDraw.Draw(q)
        qd.line([(px * SS, py * SS), ((px + 14) * SS, (py - 22) * SS)], fill=1.0, width=int(SS * 1.6))
        qd.polygon([((px + 9) * SS, (py - 14) * SS), ((px + 22) * SS, (py - 36) * SS), ((px + 16) * SS, (py - 20) * SS)], fill=1.0)
        qa = np.asarray(q, np.float32)
        img = img * (1 - qa) + 0.07 * qa
    # the lens
    if 14.6 < t < 18.8:
        u = (t - 14.6) / 4.2
        lx = 40 + (172 - 40) * u + 6 * np.sin(u * 7)
        ly = 26 + 5 * np.sin(u * 4.3)
        # it lingers over the hidden sign
        lx = lx + (HX - lx) * np.exp(-((lx - HX) / 22) ** 2) * 0.85
        R, Z = 15.0, 2.2
        d = np.sqrt((gx / SS - lx) ** 2 + (gy / SS - ly) ** 2)
        inside = d < R
        sx = np.clip(((lx + (gx / SS - lx) / Z) * SS).astype(int), 0, W * SS - 1)
        sy = np.clip(((ly + (gy / SS - ly) / Z) * SS).astype(int), 0, H * SS - 1)
        mag = page[sy, sx] * 1.15
        # under glass the sign shows through the ink, in red-dark
        mag = mag * (1 - 0.8 * hidden[sy, sx])
        img = np.where(inside, mag, img)
        ring = (d > R - 0.2) & (d < R + 1.2)
        img = np.where(ring, 0.06, img)
        glint = (d < R - 1) & (d > R - 2.5) & (gx / SS - lx < -4) & (gy / SS - ly < -4)
        img = np.where(glint, np.maximum(img, 0.75), img)
        # handle
        hd_mask = (np.abs((gx / SS - lx) - (gy / SS - ly) * -1.0) < 1.6) & (gx / SS > lx + R * 0.7) & (gy / SS > ly + R * 0.7)
        img = np.where(hd_mask, 0.05, img)
    fade = smoothstep(0.0, 0.8, t) * (1 - smoothstep(19.4, 19.95, t) * 0.0)
    frames.append(np.clip(downsample(img, SS) * fade, 0, 1))

finish("05_runes", frames, [DUR] * T, dither=True)
