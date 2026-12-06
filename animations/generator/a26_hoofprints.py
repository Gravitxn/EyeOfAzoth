"""#26 Footprints in the snow. Or are they hooves?
A snowfield at night, snow falling. Prints appear one by one, coming out of the distance
towards you, with nothing making them. They're cloven. The last pair lands right in front of you.
Then nothing. The snow slowly fills them in."""
import numpy as np
from oled import W, H, downsample, finish, smoothstep

T, DUR, SS = 196, 102, 3
HOR, F, CAMH = 22.0, 95.0, 1.6
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
CX = W / 2
STEPS = 21
r = np.random.default_rng(26)
PRINTS = []
for k in range(STEPS):
    z = 16 - k * 0.68
    side = 1 if k % 2 else -1
    X = 0.25 * np.sin(k * 0.3) + side * 0.13
    PRINTS.append((1.2 + k * 0.62, X, z, r.uniform(-0.15, 0.15)))


def proj(X, z):
    return CX + F * X / z, HOR + F * CAMH / z


def ground():
    zz = np.where(GY > HOR + 0.5, F * CAMH / np.maximum(GY - HOR, 0.5), 999)
    snow = (GY > HOR) * (0.16 + 0.34 * np.clip(6 / zz, 0, 1))
    xx = (GX - CX) * zz / F
    snow *= 1 + 0.08 * np.sin(xx * 1.3 + zz * 0.4) * np.sin(zz * 0.9)      # gentle drifts
    return snow


GROUND = ground()
trees = np.zeros(W * SS, np.float32)
for x in range(W * SS):
    X = x / SS
    trees[x] = 4 + 3 * abs(np.sin(X * 0.37)) * abs(np.sin(X * 0.11 + 1)) + 2.5 * (np.sin(X * 1.7) > 0.4)
TREES = (GY < HOR) & (GY > HOR - trees[None, :])


def frame(f):
    t = f * DUR / 1000.0
    img = GROUND.copy()
    img = np.where(TREES, 0.07, img)
    img = np.where(GY < HOR - trees[None, :], 0.03 + 0.03 * (GY / HOR), img)
    fill = smoothstep(16.6, 19.6, t)                     # snow covers the prints
    for t0, X, z, ang in PRINTS:
        if t < t0:
            continue
        a = t - t0
        px, py = proj(X, z)
        sc = F / z
        for dxm in (-0.055, 0.055):                       # two halves of the cloven hoof
            ex, ey = px + dxm * sc, py
            rx, ry = 0.045 * sc, 0.2 * F * CAMH / z ** 2 + 0.3
            rx, ry = max(rx, 0.35), max(ry, 0.3)
            d = ((GX - ex) / rx) ** 2 + ((GY - ey) / ry) ** 2
            depth = np.exp(-d ** 2) * (1 - fill)
            rim = np.exp(-(((GX - ex) / (rx * 1.3)) ** 2 + ((GY - ey + ry * 0.9) / (ry * 0.7)) ** 2)) * (1 - fill)
            img = img * (1 - 0.85 * depth) + 0.1 * rim
        if a < 0.35:                                     # a puff of kicked snow
            puff = np.exp(-(((GX - px) / (1 + 6 * a * sc / 10)) ** 2 + ((GY - py + 4 * a * sc / 10) / (0.8 + 3 * a * sc / 10)) ** 2))
            img = np.maximum(img, puff * 0.45 * (1 - a / 0.35))
    out = downsample(np.clip(img, 0, 1), SS)
    # falling snow: each flake loops exactly
    fr = np.random.default_rng(7)
    for _ in range(80):
        x0, y0, k = fr.uniform(0, W), fr.uniform(0, H), fr.integers(1, 3)
        y = (y0 + f / T * H * k) % H
        x = (x0 + 3 * np.sin(2 * np.pi * (f / T * 3 + x0 / 30))) % W
        out[int(y), int(x)] = max(out[int(y), int(x)], 0.55 + 0.2 * (k == 2))
    return out


frames = [frame(f) for f in range(T)]
finish("26_hoofprints", frames, [DUR] * T)
