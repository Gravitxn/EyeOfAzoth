"""#8 A CRT blinks peacefully. A short message pops up. And then another..."""
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, finish, draw_text, smoothstep

T, DUR = 196, 102
gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)

# (start, end, line, text, chars per second)
MSGS = [
    (3.0, 6.2, 0, "HELLO.", 8),
    (6.8, 11.2, 0, "ARE YOU STILL THERE?", 14),
    (11.8, 16.4, 0, "I CAN FEEL YOU TYPING.", 13),
    (12.9, 16.4, 1, "...", 3),
    (17.0, 19.0, 0, "SLEEP WELL.", 9),
]
# rounded-corner glass
cx, cy = W / 2, H / 2
ax, ay = W / 2 - 1, H / 2 - 1
rr = 9.0
qx = np.clip(np.abs(gx + 0.5 - cx) - (ax - rr), 0, None)
qy = np.clip(np.abs(gy + 0.5 - cy) - (ay - rr), 0, None)
glass = np.clip((rr - np.sqrt(qx ** 2 + qy ** 2)) * 1.5, 0, 1)
curve = 1 - 0.45 * (((gx - cx) / ax) ** 2 + ((gy - cy) / ay) ** 2) ** 1.5   # darker at the edges


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    # prompt line(s)
    base_y = 20
    shown_any = False
    cur_x, cur_y = 36, base_y
    for t0, t1, line, msg, cps in MSGS:
        if t0 <= t < t1:
            n = int(min(len(msg), (t - t0) * cps))
            y = base_y + line * 12
            draw_text(img, ">", 28, y, v=0.55)
            end = draw_text(img, msg[:n], 36, y, v=0.95)
            cur_x, cur_y = end + 1, y
            shown_any = True
    if not shown_any:
        draw_text(img, ">", 28, base_y, v=0.55)
        cur_x, cur_y = 36, base_y
    # cursor: blinks peacefully (twice a second), solid while typing
    typing = any(t0 <= t < t0 + len(m) / c for t0, t1, l, m, c in MSGS)
    if typing or (t * 2) % 1.0 < 0.55:
        img[cur_y + 6:cur_y + 7, cur_x:cur_x + 5] = 0.95
    # the last message wobbles out with a little roll
    if 18.4 < t < 19.0:
        k = int((t - 18.4) * 40)
        img = np.roll(img, k % H, axis=0) * (1 - (t - 18.4) / 0.6)
    # phosphor glow + scanlines + glass curvature
    glow = gaussian_filter(img, 1.6) * 0.9 + gaussian_filter(img, 5) * 0.5
    out = np.maximum(img, glow)
    scan = np.where((gy.astype(int) % 2) == 0, 1.0, 0.72)
    # soft roll bar drifting down, two passes per loop
    bar = 0.035 * np.exp(-((((gy - (H * 2.4 * f / T) % (H * 1.2) + 6)) / 4) ** 2))
    hum = 0.016 + 0.006 * np.sin(2 * np.pi * 19 * f / T)
    out = (out * scan + bar + hum * glass) * curve * glass
    # bezel edge
    edge = (glass > 0) & (glass < 1)
    out = np.where(edge, np.maximum(out, 0.18), out)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("08_crt", frames, [DUR] * T, dither=True)
