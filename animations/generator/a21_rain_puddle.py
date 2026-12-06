"""#21 Drops of rain hit the puddle. The ripples calm the soul.
A puddle on night tarmac, a street lamp's glow reflected in it. Drops land, rings spread,
cross and fade, and the reflection shivers with them. Nothing happens. That's the point."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, spline, rain

T, DUR = 196, 102
LOOP = T * DUR / 1000.0
ASPECT = 0.34                                   # rings squashed by the low viewing angle
gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)

c = Canvas(4, 0.0)
c.poly(spline([(30, 40), (60, 28), (110, 25), (160, 29), (182, 39), (170, 52), (120, 59), (64, 58), (36, 51)], n=10), 1.0)
PUDDLE = c.array()
rng = np.random.default_rng(21)
noise = rng.random((H, W)).astype(np.float32)
TARMAC = 0.035 + 0.05 * noise * (gy / H) + 0.04 * (gy / H)
# drop events (time, x, y), placed inside the puddle
DROPS = []
while len(DROPS) < 34:
    x, y = rng.uniform(40, 172), rng.uniform(29, 56)
    if PUDDLE[int(y), int(x)] > 0.9:
        DROPS.append((rng.uniform(0, LOOP), x, y, rng.uniform(0.7, 1.0)))


def ripples(t):
    field = np.zeros((H, W), np.float32)
    for t0, x0, y0, s in DROPS:
        for k in (0, 1):                         # this loop's drop and the previous loop's (so rings wrap)
            a = t - t0 + k * LOOP
            if 0 <= a < 3.2:
                d = np.sqrt((gx - x0) ** 2 + ((gy - y0) / ASPECT) ** 2)
                fade = np.exp(-a * 0.9) * s
                for j, lag in enumerate((0.0, 0.28, 0.55)):
                    aa = a - lag
                    if aa > 0:
                        r = 17 * aa ** 0.7
                        field += (np.exp(-((d - r) / 2.4) ** 2) - 0.6 * np.exp(-((d - r + 3.5) / 2.0) ** 2)) * fade * (1.0 - 0.3 * j)
                if a < 0.15:                     # the splash
                    field += 2.0 * np.exp(-(((gx - x0) / 1.0) ** 2 + ((gy - y0 + 1.5 * (1 - a / 0.15)) / 1.0) ** 2))
    return field


def frame(f):
    t = f * DUR / 1000.0
    rip = ripples(t)
    # reflection of the lamp: shifted by the ripple field's slope, so it shivers
    dy = np.gradient(rip, axis=0) * 2.5
    lamp = np.exp(-(((gx - 128) / 9) ** 2 + ((gy - 37 + dy) / 5) ** 2)) * 0.9
    sky = 0.06 + 0.05 * np.exp(-(((gx - 128) / 40) ** 2))
    refl = sky * (1 - 0.3 * np.clip(-rip, 0, 1)) + lamp + 0.55 * np.clip(rip, 0, 1.2) * (0.7 + lamp * 2.5)
    out = TARMAC * (1 - PUDDLE) + np.clip(refl, 0, 1) * PUDDLE
    # the puddle's lit rim
    rim = np.clip(np.abs(np.gradient(PUDDLE, axis=0)) + np.abs(np.gradient(PUDDLE, axis=1)), 0, 1)
    out = np.maximum(out, rim * 0.18)
    out = np.maximum(out, rain(f, n=40, seed=5, speed=9, slant=1.2, length=3, v=0.22) * (gy < 40))
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("21_rain_puddle", frames, [DUR] * T)
