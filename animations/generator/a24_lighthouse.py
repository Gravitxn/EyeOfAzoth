"""#24 The lighthouse shines in the storm. Not a guide, but a warning.
Rain, heaving sea, the beam sweeping round. Lightning once. On a later pass the beam
catches something rising out of the water. Then it's gone, and the light keeps turning."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, spline, rain, capsule

T, DUR, SS = 196, 102, 3
LX, LY = 62.0, 13.0                       # the lantern
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
SEA = 40.0
LIGHTNING = 8.8


def tower():
    c = Canvas(SS, 0.0)
    c.poly(spline([(30, 64), (34, 52), (44, 46), (58, 44), (74, 45), (86, 50), (96, 64)], n=6), 1.0)    # rock
    c.poly([(56, 44), (68, 44), (66.2, 18), (57.8, 18)], 1.0)                                         # tower
    c.rect(55.5, 16.5, 68.5, 18.2, 1.0)                                                                 # gallery
    c.rect(58.5, 10, 65.5, 16.5, 1.0)                                                                   # lantern room
    c.poly([(57.5, 10), (66.5, 10), (62, 6)], 1.0)                                                      # cap
    return c.raw()


TOWER = tower()
STRIPES = ((GY > 24) & (GY < 28)) | ((GY > 33) & (GY < 37))


def beam(theta, fog):
    """The sweeping beam as a wedge in the rain, from the lantern."""
    cx = np.cos(theta)                    # how far across the screen it points
    toward = np.sin(theta)                # > 0: towards us
    dx, dy = GX - LX, GY - LY
    along = dx * np.sign(cx + 1e-6)
    spread = 2.2 + 0.16 * np.clip(along, 0, None) / (abs(cx) + 0.15)
    wedge = np.exp(-(dy / spread) ** 2) * (along > 0) * np.exp(-np.clip(along, 0, None) / (70 * abs(cx) + 4))
    glare = np.exp(-((dx / (4 + 30 * max(toward, 0) ** 6)) ** 2 + (dy / (3 + 10 * max(toward, 0) ** 6)) ** 2))
    return wedge * fog * (0.75 + 0.25 * abs(cx)), glare * (0.6 + 0.4 * max(toward, 0) ** 4)


def tentacle(t):
    rise = smoothstep(11.0, 13.2, t) * (1 - smoothstep(15.6, 17.2, t))
    if rise <= 0:
        return None
    c = Canvas(SS, 0.0)
    sway = 0.5 * np.sin(2 * np.pi * 0.4 * t)
    h = 30 * rise
    pts = [(150, SEA + 6), (148 + 2 * sway, SEA - h * 0.35), (152 + 5 * sway, SEA - h * 0.7),
           (160 + 4 * sway, SEA - h * 0.95), (166 + 3 * sway, SEA - h * 0.85), (163, SEA - h * 0.68)]
    path = spline(pts, closed=False, n=10)
    for i, (p0, p1) in enumerate(zip(path, path[1:])):
        r = 5.0 * (1 - i / len(path)) ** 0.8 + 0.6
        capsule(c, p0, p1, r, r * 0.97, 1.0)
    return c.raw()


def frame(f):
    t = f * DUR / 1000.0
    theta = 2 * np.pi * 4 * f / T + 1.0               # four turns per loop
    flash = np.exp(-((t - LIGHTNING) / 0.08) ** 2) + 0.6 * np.exp(-((t - LIGHTNING - 0.3) / 0.06) ** 2)
    # sky: dark clouds, slightly lighter low down
    img = 0.03 + 0.04 * smoothstep(0, SEA, GY) + 0.03 * np.sin(GX * 0.05 + t * 0.3) * (GY < SEA)
    # sea: rolling swells and foam
    swell = SEA + 1.2 * np.sin(GX * 0.12 + t * 1.6) + 0.8 * np.sin(GX * 0.31 - t * 2.3)
    depth = GY - swell
    sea = (depth > 0) * (0.05 + 0.04 * np.sin(GX * 0.4 + GY * 1.3 - t * 3) * np.exp(-depth / 10))
    foam = np.exp(-(depth / 0.6) ** 2) * (0.2 + 0.25 * (np.sin(GX * 0.7 + t * 4) > 0.3))
    for k, yy in enumerate((48, 55, 61)):          # nearer wave crests
        crest = yy + 1.5 * np.sin(GX * (0.09 + 0.03 * k) - t * (1.3 + 0.4 * k) + k)
        foam += np.exp(-((GY - crest) / 0.7) ** 2) * (0.12 + 0.1 * (np.sin(GX * 0.5 + t * 2 + k) > 0.5))
    img = np.where(depth > 0, sea, img) + foam
    ten = tentacle(t)
    bm, glare = beam(theta, 1.0)
    if ten is not None:
        lit_t = np.clip(bm * 2.2 + flash, 0, 1)
        img = np.where(ten > 0.5, 0.02 + 0.65 * lit_t * (0.6 + 0.4 * np.sin(GY * 2.5)), img)    # ridged skin
    img = img + bm * 0.55
    side = np.clip((66 - GX) / 10, 0.2, 1.0)                     # lit from the left by the storm glow
    tw = (0.1 + 0.2 * STRIPES) * side * (GY < 44.5) + (GY >= 44.5) * (0.06 + 0.05 * np.sin(GX * 0.8) * np.sin(GY * 1.1))
    tw = np.where((GY > 9.5) & (GY < 16.5) & (GX > 59.5) & (GX < 64.5), 0.95, tw)  # the lamp itself
    img = np.where(TOWER > 0.5, tw + flash * 0.4, img)
    img = np.maximum(img, glare)
    img = img + flash * 0.55 * (GY < SEA)
    out = downsample(np.clip(img, 0, 1), SS)
    # lightning bolt
    if abs(t - LIGHTNING) < 0.25:
        r = np.random.default_rng(9)
        x, y = 150.0, 0.0
        while y < SEA - 4:
            nx_, ny_ = x + r.uniform(-4, 4), y + r.uniform(2, 5)
            for s in np.linspace(0, 1, 8):
                xi, yi = int(x + (nx_ - x) * s), int(y + (ny_ - y) * s)
                if 0 <= xi < W and 0 <= yi < H:
                    out[yi, xi] = 1.0
            x, y = nx_, ny_
    out = np.maximum(out, rain(f, n=90, seed=24, speed=10, slant=5, length=4, v=0.28))
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("24_lighthouse", frames, [DUR] * T)
