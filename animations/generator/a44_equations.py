"""#44 The equations tell us the language of the universe.
Three equations write themselves. Then every pixel of chalk lifts off and swirls into a
turning spiral galaxy... and later settles back into the equations, as if nothing happened."""
import numpy as np
from oled import W, H, finish, draw_text, smoothstep

T, DUR = 196, 102
EQ = [("E = MC^2", 64, 4, 2), ("F = G M1 M2 / R^2", 50, 26, 1), ("S = K LN W", 74, 40, 1)]
CX, CY = 104.0, 32.0

text = np.zeros((H, W), np.float32)
order = np.zeros((H, W), np.float32)
for k, (s, x, y, sc) in enumerate(EQ):
    tmp = np.zeros((H, W), np.float32)
    draw_text(tmp, s, x, y, v=1.0, scale=sc)
    xs = np.arange(W)[None, :]
    order = np.where(tmp > 0, k * 2.3 + 0.6 + (xs - x) / (len(s) * 6 * sc) * 1.9, order)
    text = np.maximum(text, tmp)
PY, PX = np.nonzero(text > 0)
PO = order[PY, PX]                                  # when each pixel is written (s)
n = len(PX)
r = np.random.default_rng(44)
# galaxy targets: two log-spiral arms plus a core
arm = r.integers(0, 2, n)
u = r.random(n)
rad = 3 + 26 * u ** 0.8
ang0 = arm * np.pi + 1.9 * np.log(rad / 3 + 1) * 2 + r.normal(0, 0.25, n)
core = r.random(n) < 0.2
rad = np.where(core, r.random(n) * 4, rad)


def frame(f):
    t = f * DUR / 1000.0
    out = np.zeros((H, W), np.float32)
    go = smoothstep(7.2, 9.6, t)                      # text -> galaxy
    back = smoothstep(15.6, 18.0, t)                  # galaxy -> text
    mix = go * (1 - back)
    spin = (t - 7.2) * 0.35 / (0.3 + rad / 20)        # inner stars turn faster
    gx = CX + rad * np.cos(ang0 + spin) * 1.6        # flattened: seen at an angle
    gy = CY + rad * np.sin(ang0 + spin) * 0.55
    swirl = np.sin(np.pi * mix) * 0.8                 # extra twist while travelling
    dx, dy = PX + (gx - PX) * mix, PY + (gy - PY) * mix
    ax, ay = dx - CX, dy - CY
    dx, dy = CX + ax * np.cos(swirl) - ay * np.sin(swirl), CY + ax * np.sin(swirl) + ay * np.cos(swirl)
    written = (t >= PO) | (t > 7.0)
    bright = np.where(mix > 0.5, 0.45 + 0.5 * (core | (r.random(n) > 0.85)), 0.85)
    if t > 19.2:
        bright = bright * (1 - smoothstep(19.2, 19.95, t))
    xi, yi = np.round(dx).astype(int), np.round(dy).astype(int)
    ok = written & (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    np.maximum.at(out, (yi[ok], xi[ok]), bright[ok] if np.ndim(bright) else bright)
    # the galaxy's glowing heart
    if mix > 0:
        yy, xx = np.mgrid[0:H, 0:W]
        out = np.maximum(out, mix * 0.55 * np.exp(-(((xx - CX) / 7) ** 2 + ((yy - CY) / 3) ** 2)))
    # a chalk cursor while writing
    if t < 7.0:
        live = PO[(PO <= t)]
        if len(live) and t < PO.max() + 0.2:
            i = np.argmax(np.where(PO <= t, PO, -1))
            out[max(PY[i] - 1, 0):PY[i] + 2, min(PX[i] + 2, W - 1)] = 0.6
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("44_equations", frames, [DUR] * T, dither=False)
