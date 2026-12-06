"""#11 Inkblots. Fire is to warmth, as radiation is to... NOTHING. (You can't feel it.)
Then the flashes begin: the cosmic-ray light flashes Apollo crews saw with eyes closed.
Original symmetrical blots that slowly change shape (a nod to Rorschach, 1921)."""
import numpy as np
from oled import W, H, downsample, finish, draw_text, text_width, smoothstep

T, DUR, SS = 196, 102, 2
rng = np.random.default_rng(1921)
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS
MX = W / 2
AX = np.abs(GX - MX)          # mirror: left side = right side

N = 26
blobs = []
for i in range(N):
    blobs.append(dict(
        x=rng.uniform(1, 38), y=rng.uniform(6, 36), r=rng.uniform(3, 7.5),
        ax=rng.uniform(1, 7), ay=rng.uniform(1, 3.5), k=int(rng.integers(1, 3)), ph=rng.uniform(0, 6.3)))
specks = [(rng.uniform(4, 52), rng.uniform(2, 42), rng.uniform(0.6, 1.6), rng.uniform(0, 6.3)) for _ in range(22)]


def frame(f):
    t = f * DUR / 1000.0
    ph = 2 * np.pi * f / T
    field = np.zeros_like(GX)
    for b in blobs:
        bx = b['x'] + b['ax'] * np.sin(b['k'] * ph + b['ph'])
        by = b['y'] + b['ay'] * np.cos(b['k'] * ph + b['ph'] * 1.3)
        field += np.exp(-((AX - bx) ** 2 + (GY - by) ** 2) / (b['r'] ** 2))
    for sx, sy, sr, sp in specks:
        r = sr * (0.6 + 0.4 * np.sin(ph + sp))
        field += 1.4 * np.exp(-((AX - sx) ** 2 + (GY - sy) ** 2) / (r ** 2))
    ink = smoothstep(0.85, 1.05, field)
    # pooled ink is uneven inside
    tex = 0.75 + 0.25 * np.tanh(field - 1.8)
    img = ink * tex * 0.85
    # crisp edge
    edge = (ink > 0.1) & (ink < 0.9)
    img = np.where(edge, img * 1.1, img)
    out = downsample(img, SS)
    out[45:, :] *= 0.08     # leave room for the words
    # words
    a1 = smoothstep(2.0, 2.8, t) * (1 - smoothstep(18.6, 19.4, t))
    l1 = "FIRE IS TO WARMTH,"
    l2 = "AS RADIATION IS TO"
    if t > 2.0:
        n = int(min(len(l1), (t - 2.0) * 10))
        draw_text(out, l1[:n], (W - text_width(l1)) / 2, 47, v=0.8 * a1)
    if t > 6.0:
        n = int(min(len(l2), (t - 6.0) * 10))
        lx = (W - text_width(l2) - 6 - 48) / 2
        draw_text(out, l2[:n], lx, 56, v=0.8 * a1)
        if n == len(l2):
            x0 = int(lx + text_width(l2) + 6)
            out[63:64, x0:x0 + 47] = np.maximum(out[63:64, x0:x0 + 47], 0.5 * a1)
            ans = "NOTHING."
            k = int(np.clip((t - 11.2) * 5, 0, len(ans)))      # typed slowly, deliberately
            end = draw_text(out, ans[:k], x0, 56, v=1.0 * a1)
            if (t * 1.6) % 1.0 < 0.5 and k < len(ans):
                out[56:63, end:end + 1] = np.maximum(out[56:63, end:end + 1], 0.9 * a1)
    # ...almost nothing: the flashes astronauts see with their eyes shut
    if t > 13.0:
        rate = smoothstep(13.0, 17.0, t) * (1 - smoothstep(18.4, 19.2, t))
        r = np.random.default_rng(f * 7919)
        for _ in range(int(rate * 6)):
            x, y = int(r.integers(0, W)), int(r.integers(0, 54))
            if r.random() < 0.35:   # a short streak now and then
                L = int(r.integers(2, 5))
                out[y, x:x + L] = 0.95
            else:
                out[y, x] = 1.0
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("11_inkblots", frames, [DUR] * T, dither=True)
