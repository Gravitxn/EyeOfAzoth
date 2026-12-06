"""#19 Looks like this one's corrupt. But if I squint...
A broken file: shifted blocks, smeared rows, static. Black lids close in from top and bottom
as if you're squinting, and for a few seconds the picture underneath comes clear. It was looking back."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, lit, spline

T, DUR, SS = 196, 102, 4
BS = 8                                                     # corruption block size


def hidden_face():
    c = Canvas(SS, 0.0)
    c.poly(spline([(104, 4), (122, 9), (128, 26), (122, 46), (104, 58), (86, 46), (80, 26), (86, 9)], n=10), 1.0)
    m = c.raw()
    face = lit(m, light=(0.3, -0.8, 0.6), blur=3 * SS, base=0.85, amb=0.25)
    gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / SS
    for ex in (95, 113):                                   # deep sockets with a pinprick of light
        sock = np.exp(-(((gx - ex) / 6.5) ** 2 + ((gy - 25) / 4.2) ** 2))
        face *= 1 - 0.95 * sock
        face = np.maximum(face, np.exp(-(((gx - ex) / 0.9) ** 2 + ((gy - 25.5) / 0.9) ** 2)))
    face *= 1 - 0.5 * np.exp(-(((gx - 104) / 2.5) ** 2 + ((gy - 35) / 3) ** 2))    # nose shadow
    smile = Canvas(SS, 0.0)
    smile.line(spline([(88, 41), (96, 46), (104, 47.5), (112, 46), (120, 41)], closed=False, n=8), 1.0, 1.4)
    face = face * (1 - 0.9 * smile.raw())
    return downsample(np.clip(face, 0, 1), SS)


FACE = hidden_face()
rng_static = np.random.default_rng(7)
STATIC = [rng_static.random((H, W)).astype(np.float32) for _ in range(12)]


def corrupt(img, amount, f):
    r = np.random.default_rng(1000 + f // 2)              # changes every other frame: jittery, not strobing
    out = img.copy()
    for by in range(0, H, BS):
        for bx in range(0, W, BS):
            p = r.random()
            if p < 0.35 * amount:                          # block pulled from somewhere else
                sy, sx = r.integers(0, H // BS) * BS, r.integers(0, W // BS) * BS
                out[by:by + BS, bx:bx + BS] = img[sy:sy + BS, sx:sx + BS]
            elif p < 0.5 * amount:                         # dead block
                out[by:by + BS, bx:bx + BS] = r.random() * 0.15
            elif p < 0.62 * amount:                        # static
                out[by:by + BS, bx:bx + BS] = STATIC[f % 12][by:by + BS, bx:bx + BS] * 0.6
    for y in range(H):                                     # torn rows
        if r.random() < 0.25 * amount:
            out[y] = np.roll(out[y], int(r.normal(0, 18 * amount)))
    if r.random() < 0.5 * amount:                          # smear: a row repeated downwards
        y0 = r.integers(5, H - 10); out[y0:y0 + r.integers(3, 12)] = out[y0]
    levels = 2 + int(14 * (1 - amount))                    # posterised when badly broken
    return np.round(out * (levels - 1)) / (levels - 1)


def frame(f):
    t = f * DUR / 1000.0
    squint = smoothstep(9.2, 11.2, t) * (1 - smoothstep(14.6, 15.8, t))
    amount = 0.95 - 0.9 * smoothstep(10.0, 11.6, t) * (1 - smoothstep(14.2, 15.2, t))
    img = corrupt(FACE, amount, f)
    # error labels while broken
    if amount > 0.5:
        lab = np.zeros((H, W), np.float32)
        if (f // 3) % 4 != 0:
            draw_text(lab, "ERR 0X00F3", 26, 2, v=0.5)
        if (f // 5) % 3 != 1:
            draw_text(lab, "CRC FAIL", 134, 55, v=0.45)
        img = np.maximum(img * 0.85, lab)
    # the squint: lids close from top and bottom, soft-edged
    gy = np.arange(H, dtype=np.float32)[:, None]
    gap = 32 - 15 * squint
    lid = smoothstep(gap, gap - 3, np.abs(gy - 31.5))
    img = img * lid
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("19_corrupt", frames, [DUR] * T, dither=True)
