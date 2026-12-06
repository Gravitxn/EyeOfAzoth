"""#29 Huh. A keyboard in a keyboard screen. Nice joke...
A keyboard with a little screen; on the screen, the same keyboard; on its screen... We zoom in
forever (a Droste loop), keys pressing away at every level. After 20 s we're exactly where we started."""
import numpy as np
from scipy.ndimage import map_coordinates
from oled import W, H, Canvas, finish, smoothstep

T, DUR = 196, 102
BS = 6                                        # base image resolution multiplier
SW, SH = 26.0, 8.0                            # the keyboard's screen (same shape as the real one: 3.25:1)
S0 = np.array([164.0, 9.0])                   # its top-left corner
K = W / SW                                    # 8x smaller each level
P = S0 * K / (K - 1)                          # the fixed point of the zoom

KEYS = []
for row, (y, n, x0, w) in enumerate([(9, 8, 14, 15), (21, 14, 14, 11), (31, 14, 18, 11), (41, 13, 22, 11), (51, 12, 26, 11)]):
    for i in range(n):
        KEYS.append((x0 + i * (w + 1.2), y, w, 8.2 if row == 0 else 8.6))
KEYS.append((26 + 12 * 12.2, 51, 24, 8.6))   # a wide key on the bottom row
r = np.random.default_rng(29)
PRESS = [(r.uniform(0, 20), r.integers(0, len(KEYS))) for _ in range(46)]


def base(t):
    c = Canvas(BS, 0.0)
    c.rect(6, 4, 202, 62, 0.16)                       # the case
    c.rect(7, 5, 201, 6, 0.28)                        # top edge highlight
    for k, (x, y, w, h) in enumerate(KEYS):
        down = 0.0
        for tp, kk in PRESS:
            if kk == k:
                dt = (t - tp) % 20.0
                down = max(down, np.exp(-(dt / 0.12) ** 2) if dt < 0.5 else 0)
        oy = 0.8 * down
        c.rect(x, y + oy, x + w, y + h, 0.09)                 # key wall
        c.rect(x + 1, y + 0.6 + oy, x + w - 1, y + h - 1.8, 0.34 - 0.12 * down)   # key top
        c.rect(x + 1, y + 0.6 + oy, x + w - 1, y + 1.4 + oy, 0.45 - 0.15 * down)
    c.rect(S0[0] - 1.2, S0[1] - 1.2, S0[0] + SW + 1.2, S0[1] + SH + 1.2, 0.05)   # screen bezel
    return c.raw()


def frame(f):
    t = f * DUR / 1000.0
    B = base(t)
    z = K ** (t / 20.0)
    qy, qx = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    x = P[0] + (qx - P[0]) / z
    y = P[1] + (qy - P[1]) / z
    for _ in range(6):                                # step into the screen as many times as needed
        inside = (x > S0[0]) & (x < S0[0] + SW) & (y > S0[1]) & (y < S0[1] + SH)
        x = np.where(inside, (x - S0[0]) * K, x)
        y = np.where(inside, (y - S0[1]) * K, y)
    # supersample a 2x2 grid per output pixel for smooth edges
    out = np.zeros((H, W), np.float32)
    for dy in (-0.25, 0.25):
        for dx in (-0.25, 0.25):
            xx = P[0] + (qx + dx - P[0]) / z; yy = P[1] + (qy + dy - P[1]) / z
            for _ in range(6):
                inside = (xx > S0[0]) & (xx < S0[0] + SW) & (yy > S0[1]) & (yy < S0[1] + SH)
                xx = np.where(inside, (xx - S0[0]) * K, xx); yy = np.where(inside, (yy - S0[1]) * K, yy)
            out += map_coordinates(B, [yy * BS - 0.5, xx * BS - 0.5], order=1, mode="nearest") / 4
    # screens glow faintly (the deeper ones are dimmer, like looking through glass)
    return np.clip(out * 1.35, 0, 1)


frames = [frame(f) for f in range(T)]
finish("29_keyboard_droste", frames, [DUR] * T)
