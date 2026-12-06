"""#10 Containment warnings fade in and out. Pay attention, dear user.
Original 'facility' styling: no third-party logos."""
import numpy as np
from oled import W, H, Canvas, finish, draw_text, text_width, smoothstep

T, DUR = 196, 102
gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)

CARDS = [  # start, end, lines [(text, scale, value, flash)]
    (0.3, 5.0, [("! WARNING !", 2, 1.0, False), ("ANOMALOUS EVENT IN PROGRESS", 1, 0.7, False)]),
    (5.2, 9.8, [("OBJECT CLASS: UNKNOWN", 1, 0.7, False), ("CONTAINMENT", 2, 0.9, False), ("BREACHED", 1, 1.0, True)]),
    (10.0, 14.8, [("DO NOT LOOK AWAY FROM", 1, 0.85, False), ("THIS SCREEN.", 2, 1.0, False)]),
    (15.0, 19.7, [("PAY", 2, 1.0, False), ("ATTENTION,", 2, 1.0, False), ("DEAR USER.", 1, 0.8, False)]),
]


def triangle(img, cx, cy, s, v):
    c = Canvas(3, 0.0)
    c.poly([(cx, cy - s), (cx + s * 1.15, cy + s * 0.8), (cx - s * 1.15, cy + s * 0.8)], 1.0)
    c.poly([(cx, cy - s + 3), (cx + s * 1.15 - 3.4, cy + s * 0.8 - 1.6), (cx - s * 1.15 + 3.4, cy + s * 0.8 - 1.6)], 0.0)
    tri = c.array()
    draw_text(tri, "!", cx - 2.5, cy - 2, v=1.0)
    return np.maximum(img, tri * v)


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    # hazard stripes, crawling (2 full wraps per loop)
    shift = 2 * 16 * f / T * 8
    stripes = ((gx + gy + shift) // 8 % 2 == 0).astype(np.float32)
    band = (gy < 5) | (gy >= H - 5)
    img = np.where(band, stripes * 0.45, img)
    # cards
    for t0, t1, lines in CARDS:
        if not (t0 <= t <= t1):
            continue
        a = smoothstep(t0, t0 + 0.5, t) * (1 - smoothstep(t1 - 0.5, t1, t))
        heights = [7 * s for _, s, _, _ in lines]
        gap = 4 if len(lines) < 3 or sum(heights) < 40 else 3
        y = (H - (sum(heights) + gap * (len(lines) - 1))) / 2
        for (txt, s, v, flash), h in zip(lines, heights):
            vv = v * a
            if flash and (t * 3) % 1.0 > 0.6:
                vv *= 0.15
            tri = t0 < 10.0                       # cards 1-2 have room for the triangle
            x0, x1 = (52, 184) if tri else (24, 184)
            x = x0 + (x1 - x0 - text_width(txt) * s) / 2
            draw_text(img, txt, x, y, v=vv, scale=s)
            y += h + gap
        if t0 < 10.0:
            img = triangle(img, 37, H / 2, 9, 0.9 * a * (0.75 + 0.25 * np.sin(2 * np.pi * t * 1.5)))
        # glitch slice as the card changes
        if t1 - 0.35 < t < t1:
            row = int((t * 97) % (H - 10)) + 5
            img[row:row + 3] = np.roll(img[row:row + 3], int(6 * np.sin(t * 40)), axis=1)
    # faint redacted bars bottom-right on card 2
    if 5.2 < t < 9.8:
        a = smoothstep(5.2, 5.7, t) * (1 - smoothstep(9.3, 9.8, t))
        img[H - 10:H - 7, 124:170] = np.maximum(img[H - 10:H - 7, 124:170], 0.5 * a)
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("10_warnings", frames, [DUR] * T, dither=False)
