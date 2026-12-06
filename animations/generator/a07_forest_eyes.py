"""#7 A dark forest seems quiet at first. Something lurks in the bushes. Are those eyes?"""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep

T, DUR, SS = 196, 102, 3
rng = np.random.default_rng(77)
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS

# moonlit haze behind the trees, brightest high up
sky = 0.05 + 0.10 * np.exp(-(((GX - 140) / 70) ** 2 + ((GY - 8) / 22) ** 2))

back_trees = [(rng.uniform(0, W), rng.uniform(1.5, 3.5)) for _ in range(16)]
front_trees = [(12, 7.0), (58, 5.0), (121, 8.5), (170, 6.0), (199, 4.5)]
bushes = [  # x, y, size, sway phase
    (30, 54, 1.0, 0.0), (92, 55, 1.25, 1.3), (150, 53, 1.1, 2.1), (190, 56, 0.9, 0.7), (64, 58, 0.8, 2.9),
]
blobs = {i: [(rng.uniform(-14, 14) * s, rng.uniform(-6, 2) * s, rng.uniform(4, 8) * s) for _ in range(9)]
         for i, (x, y, s, p) in enumerate(bushes)}
fog_phase = rng.uniform(0, 6.3, 6)

# eyes: (bush index, dx, dy, appear, vanish, size, blinks)
EYES = [
    (0, 2, -4, 6.0, 9.6, 1.0, [8.0]),
    (2, -3, -5, 11.8, 18.6, 1.3, [13.6, 15.9]),
    (1, 4, -6, 16.3, 18.6, 1.1, [17.4]),
    (3, -1, -3, 16.8, 18.6, 0.9, []),
    (4, 0, -3, 17.2, 18.6, 0.8, []),
]


def frame(f):
    t = f * DUR / 1000.0
    wind = np.sin(2 * np.pi * t / 6.5)
    img = sky.copy()
    # distant trunks in haze
    c = Canvas(SS, 0.0)
    for x, w in back_trees:
        sway = wind * 0.6
        c.poly([(x - w, 64), (x + w, 64), (x + w * 0.6 + sway, -2), (x - w * 0.6 + sway, -2)], 1.0)
    m = c.raw()
    img = img * (1 - m * 0.55)
    # low fog band, drifting (whole wraps per loop)
    fog = np.zeros_like(GX)
    for k, ph in enumerate(fog_phase):
        fog += np.sin(2 * np.pi * ((k + 1) * GX / W + (k % 3 + 1) * f / T) + ph)
    fog = np.clip(0.07 + 0.03 * fog / 3, 0, 0.12) * np.exp(-((GY - 50) / 9) ** 2)
    img = img + fog
    # front trunks: black with a faint moonlit right edge
    c = Canvas(SS, 0.0)
    for x, w in front_trees:
        sway = wind * 0.9
        c.poly([(x - w, 64), (x + w, 64), (x + w * 0.7 + sway, -2), (x - w * 0.7 + sway, -2)], 1.0)
        # a branch or two
        c.line([(x + sway * 0.6, 14), (x + 16 + sway, 4)], 1.0, 1.6)
        c.line([(x + sway * 0.7, 24), (x - 14 + sway, 15)], 1.0, 1.3)
    tm = c.raw() > 0.5
    rim = tm & ~np.roll(tm, -2, axis=1)
    img = np.where(tm, np.where(rim, 0.12, 0.0), img)
    # bushes
    c = Canvas(SS, 0.0)
    rustle = {}
    for i, (x, y, s, p) in enumerate(bushes):
        r = 0.6 * np.sin(2 * np.pi * t / 3.1 + p)
        if i == 2 and 13.8 < t < 15.0:    # something moves in this one
            r += 1.6 * np.sin(2 * np.pi * t * 4)
        rustle[i] = r
        for bx, by, br in blobs[i]:
            c.ellipse(x + bx + r * (by + 6) / 6, y + by, br, br * 0.8, 1.0)
    bm = c.raw() > 0.5
    top = bm & ~np.roll(bm, SS, axis=0)
    img = np.where(bm, np.where(top, 0.08, 0.0), img)
    # eyes
    for bi, dx, dy, a0, a1, sz, blinks in EYES:
        if not (a0 <= t <= a1):
            continue
        x, y, s, _ = bushes[bi]
        cx, cy = x + dx + rustle[bi] * 0.3, y + dy
        op = smoothstep(a0, a0 + 0.5, t) * (1 - smoothstep(a1 - 0.35, a1, t))
        for bt in blinks:
            if bt <= t <= bt + 0.25:
                op *= 0.08
        for side in (-1, 1):
            ex = cx + side * 2.6 * sz
            e = np.exp(-(((GX - ex) / (1.25 * sz)) ** 2 + ((GY - cy) / (0.15 + 0.8 * sz * op)) ** 2))
            img = np.maximum(img, e * 0.95 * min(1, op * 1.3))
    return np.clip(downsample(img, SS), 0, 1)


frames = [frame(f) for f in range(T)]
finish("07_forest_eyes", frames, [DUR] * T, dither=True)
