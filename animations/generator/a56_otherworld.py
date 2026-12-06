"""#56 The otherworld. (Corridor series: survival-horror mood, original scene.)
An ordinary hallway wall: striped paper, a framed picture, a door. The light stutters, a siren pulses,
and the wall peels away like burning paper, flakes drifting up, revealing rusted grating, stains,
a slow fan and a swaying chain behind. Then it all grows back, as if it never happened."""
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, Canvas, downsample, finish, smoothstep, rot

T, DUR, SS = 196, 102, 2
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
r = np.random.default_rng(56)
NOISE = gaussian_filter(r.random((H * SS, W * SS)).astype(np.float32), 5 * SS)
NOISE = (NOISE - NOISE.min()) / (NOISE.max() - NOISE.min())
FINE = r.random((H * SS, W * SS)).astype(np.float32)


def normal_wall():
    img = 0.2 + 0.05 * (np.sin(GX * 1.2) > 0.3)                       # striped wallpaper
    img = np.where(GY > 54, 0.12, img); img = np.where(np.abs(GY - 54) < 0.6, 0.3, img)   # skirting
    c = Canvas(SS, 0.0)
    c.rect(56, 12, 84, 34, 0.35); c.rect(58, 14, 82, 32, 0.12)       # a framed picture: hills at dusk
    c.poly([(58, 32), (66, 24), (72, 27), (82, 20), (82, 32)], 0.22)
    c.rect(120, 10, 146, 54, 0.14); c.rect(122, 12, 144, 54, 0.24)   # a door
    c.ellipse(140, 34, 1.2, 1.2, 0.5)
    c.rect(100, 28, 104, 33, 0.35)                                    # light switch
    m = c.raw()
    return np.where(m > 0, m, img)


def other_wall():
    mesh = ((np.abs(((GX + GY) % 6) - 3) < 0.6) | (np.abs(((GX - GY) % 6) - 3) < 0.6))
    img = 0.03 + 0.1 * mesh * (0.5 + 0.5 * FINE)
    rust = gaussian_filter(r.random((H * SS, W * SS)).astype(np.float32), 2 * SS)
    img = img * (0.6 + 0.8 * rust)
    stains = gaussian_filter((r.random((H * SS, W * SS)) > 0.997).astype(np.float32), 4 * SS) * 60
    img = img * (1 - np.clip(stains, 0, 0.8))
    for y in (8, 50):                                                  # pipes
        img = np.where(np.abs(GY - y) < 1.5, 0.12 + 0.08 * (GY < y), img)
    return img


NORMAL, OTHER = normal_wall(), other_wall()


def frame(f):
    t = f * DUR / 1000.0
    p = smoothstep(6.0, 11.0, t) * (1 - smoothstep(14.8, 18.4, t))
    siren = 0.78 + 0.22 * np.sin(2 * np.pi * 1.2 * (t - 5.0)) if 5.0 < t < 14.8 else 1.0
    flick = 0.4 if (4.0 < t < 4.15 or 4.5 < t < 4.6 or 5.4 < t < 5.5) else 1.0
    other = OTHER.copy()
    # the otherworld's slow fan, throwing shadows, and a swaying chain
    a = 2 * np.pi * 0.35 * t
    fx, fy = 164.0, 26.0
    ang = (np.arctan2(GY - fy, GX - fx) - a) % (2 * np.pi / 3)
    blades = (np.hypot(GX - fx, GY - fy) < 13) & (ang < 0.7)
    other = np.where(np.hypot(GX - fx, GY - fy) < 14, np.where(blades, 0.02, other * 1.5 + 0.05), other)
    cx = 40 + 4 * np.sin(2 * np.pi * 0.25 * t)
    for k in range(10):
        lx = 40 + (cx - 40) * k / 9
        other = np.where(np.hypot(GX - lx, (GY - k * 4.5) * 0.7) < 1.3, 0.3, other)
    peeled = NOISE < p * 1.08 - 0.04
    edge = (NOISE >= p * 1.08 - 0.04) & (NOISE < p * 1.08 + 0.02) & (p > 0.01) & (p < 0.99)
    img = np.where(peeled, other, NORMAL)
    img = np.where(edge, 0.55 * (0.5 + 0.5 * FINE), img)                # glowing curling edge
    out = downsample(np.clip(img * siren * flick, 0, 1), SS)
    # flakes drifting up off the peel front
    if 6.0 < t < 11.5 or 14.8 < t < 18.4:
        rr = np.random.default_rng(f)
        ys, xs = np.nonzero(edge[::SS, ::SS])
        if len(xs):
            idx = rr.choice(len(xs), min(30, len(xs)), replace=False)
            for i in idx:
                x, y = xs[i], ys[i] - rr.integers(0, 8)
                if 0 <= y < H:
                    out[y, x] = 0.6
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("56_otherworld", frames, [DUR] * T)
