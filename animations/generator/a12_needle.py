"""#12 Only the needle knows where to find the vein.
Horror-lab: a syringe draws glowing serum from a vial; a heart monitor quickens."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes

T, DUR, SS = 196, 102, 3
LOOP = T * DUR / 1000.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS
rng = np.random.default_rng(12)

# heart rate (bpm) over the loop: calm, quickening, calm again; whole number of beats per loop
ts = np.linspace(0, LOOP, 2001)
bpm = 62 + 58 * np.exp(-((ts - 14.5) / 3.2) ** 2)
phase = np.concatenate([[0], np.cumsum((bpm[1:] / 60) * np.diff(ts))])
beats_total = phase[-1]
phase *= np.round(beats_total) / beats_total
NB = np.round(beats_total)


def beat_phase(t):
    t = np.asarray(t, dtype=np.float64)
    k = np.floor(t / LOOP)
    return np.interp(t - k * LOOP, ts, phase) + k * NB


def ecg(p):
    u = p % 1.0
    return (0.12 * np.exp(-((u - 0.18) / 0.03) ** 2) - 0.25 * np.exp(-((u - 0.30) / 0.012) ** 2)
            + 1.0 * np.exp(-((u - 0.33) / 0.012) ** 2) - 0.35 * np.exp(-((u - 0.37) / 0.014) ** 2)
            + 0.22 * np.exp(-((u - 0.6) / 0.05) ** 2))


bubbles = [(rng.uniform(0, 1), rng.uniform(-3, 3), rng.uniform(0.5, 1.0), int(rng.integers(1, 4))) for _ in range(9)]


def frame(f):
    t = f * DUR / 1000.0
    fill = keyframes(t, [(0, 0.0), (3.0, 0.0), (8.5, 1.0), (20, 1.0)])
    pull = fill
    insert = keyframes(t, [(0, 1.0), (8.8, 1.0), (10.6, 0.0), (20, 0.0)])   # needle depth in vial
    tilt = keyframes(t, [(0, 0.0), (10.6, 0.0), (11.6, -0.22), (17.0, -0.22), (18.4, 0.0), (20, 0.0)])
    tap = 1.2 * np.sin(2 * np.pi * 9 * (t - 12.0)) * np.exp(-3 * (t - 12.0)) if 12.0 < t < 13.4 else 0.0
    fade = smoothstep(0.0, 0.8, t) * (1 - smoothstep(18.9, 19.9, t))

    c = Canvas(SS, 0.0)
    bx0, bx1, by0, by1 = 66.0, 122.0, 22.0, 32.0
    cx, cy = 122.0, 27.0       # pivot at the needle hub
    off = (1 - insert) * -14.0  # withdraw to the left
    R = lambda pts: [(cx + (x + off - cx) * np.cos(tilt) - (y + tap - cy) * np.sin(tilt),
                      cy + (x + off - cx) * np.sin(tilt) + (y + tap - cy) * np.cos(tilt)) for x, y in pts]
    # vial (only while the needle's in or nearby)
    vial_a = 1 - smoothstep(10.6, 11.6, t) + smoothstep(18.4, 19.4, t)
    vial_a = min(1.0, vial_a)
    if vial_a > 0.01:
        c.rect(158, 15, 182, 39, 0.24 * vial_a)
        c.rect(160, 17, 180, 37, 0.06 * vial_a)
        c.rect(152, 19, 159, 35, 0.4 * vial_a)        # rubber stopper
        level = 1 - fill * 0.85
        c.rect(160 + (1 - level) * 20, 17, 180, 37, 0.55 * vial_a)   # glowing serum drains from the left
        c.rect(162, 18, 180, 19, 0.45 * vial_a)        # glass highlight
    # plunger
    px = (bx1 - 4) - pull * 36
    c.poly(R([(px - 56, 25.5), (px, 25.5), (px, 28.5), (px - 56, 28.5)]), 0.32)
    c.poly(R([(px - 59, 19), (px - 56, 19), (px - 56, 35), (px - 59, 35)]), 0.5)   # thumb rest
    # barrel
    c.poly(R([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]), 0.12)
    # serum inside barrel (from the needle end back to the plunger)
    if fill > 0:
        c.poly(R([(px + 2, by0 + 1), (bx1 - 1, by0 + 1), (bx1 - 1, by1 - 1), (px + 2, by1 - 1)]), 0.62)
    c.poly(R([(px, by0 + 0.6), (px + 2.2, by0 + 0.6), (px + 2.2, by1 - 0.6), (px, by1 - 0.6)]), 0.08)  # rubber seal
    for k in range(7):
        mx = bx1 - 6 - k * 7
        c.line(R([(mx, by0), (mx, by0 + (3 if k % 2 else 4.5))]), 0.75, 0.5)
    c.line(R([(bx0, by0 + 0.6), (bx1, by0 + 0.6)]), 0.55, 0.6)   # glass edge
    c.poly(R([(bx0 - 2, by0 - 3), (bx0, by0 - 3), (bx0, by1 + 3), (bx0 - 2, by1 + 3)]), 0.4)  # finger flange
    # hub + needle
    c.poly(R([(bx1, by0 + 2.5), (bx1 + 6, by0 + 3.5), (bx1 + 6, by1 - 3.5), (bx1, by1 - 2.5)]), 0.35)
    c.line(R([(bx1 + 6, 27), (bx1 + 34, 27)]), 0.85, 0.55)
    img = c.raw()
    # bubbles rising in the serum
    if fill > 0.2:
        for u0, dy, r, k in bubbles:
            u = (u0 + k * t / LOOP * 3) % 1.0
            x = px + 4 + (bx1 - px - 8) * u
            y = 27 + dy * np.cos(u * 9) - 0
            (xx, yy), = R([(x, y)])
            img = np.maximum(img, 0.9 * np.exp(-((GX - xx) ** 2 + (GY - yy) ** 2) / (r * r)) * (np.abs(((GX - xx) ** 2 + (GY - yy) ** 2) - r * r * 0.6) < r))
    # the bead at the tip, and its glint
    if 13.6 < t < 18.4:
        (tx, ty), = R([(bx1 + 34.5, 27.6)])
        a = smoothstep(13.6, 14.4, t) * (1 - smoothstep(17.6, 18.4, t))
        img = np.maximum(img, 0.85 * a * np.exp(-((GX - tx) ** 2 + (GY - ty - 0.6) ** 2) / 1.3))
        if 15.2 < t < 15.9:
            g = np.sin(np.pi * (t - 15.2) / 0.7)
            star = np.exp(-(((GX - tx) / 0.4) ** 2 + ((GY - ty) / 3.2) ** 2)) + np.exp(-(((GX - tx) / 3.2) ** 2 + ((GY - ty) / 0.4) ** 2))
            img = np.maximum(img, np.clip(star, 0, 1) * g)
    out = downsample(img, SS)
    # heart monitor along the bottom: 3 s of trace, newest on the right
    E0, E1 = 24, 184
    xs = np.arange(W)
    tt = t - (E1 - 1 - xs) / (E1 - E0) * 3.0
    v = ecg(beat_phase(tt))
    ys = np.clip(np.round(56 - v * 7), 46, 63).astype(int)
    for x in range(E0, E1):
        age = (E1 - 1 - x) / (E1 - E0)
        out[ys[x], x] = max(out[ys[x], x], 0.85 * (1 - age) ** 1.5 + 0.08)
        if x > E0:
            lo, hi = sorted((ys[x - 1], ys[x]))
            out[lo:hi + 1, x] = np.maximum(out[lo:hi + 1, x], 0.85 * (1 - age) ** 1.5 + 0.08)
    out[ys[E1 - 1] - 1:ys[E1 - 1] + 2, E1 - 2:E1] = 1.0
    return np.clip(out * fade + out * 0 , 0, 1) if False else np.clip(np.where(np.arange(H)[:, None] >= 44, out, out * fade), 0, 1)


frames = [frame(f) for f in range(T)]
finish("12_needle", frames, [DUR] * T, dither=False)
