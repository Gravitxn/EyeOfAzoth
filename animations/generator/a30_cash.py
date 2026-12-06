"""#30 Her thumb glides over the stack of cash. Heading out?
A gloved thumb riffles a fan of banknotes, each one flicking back into place. Twice.
The stack is squared up and lifted away. A door opens a slit of light; a shadow passes; it shuts."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, lit, capsule, rot, draw_text

T, DUR, SS = 196, 102, 3
N = 24
X0, X1, BASE = 46.0, 150.0, 48.0                     # the brick of notes, side on
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
RIFFLES = ((1.4, 5.6), (7.4, 12.0))


def bend(i, t):
    """How far note i's free end is curled up by the thumb (radians)."""
    for t0, t1 in RIFFLES:
        if t0 - 0.8 < t < t1 + 0.8:
            ti = t0 + (t1 - t0) * i / (N - 1)               # bottom notes are let go first
            if t < ti:
                return 0.55 * smoothstep(t0 - 0.8, t0 - 0.1, t), ti
            a = t - ti
            return 0.08 * np.exp(-a * 6) * np.cos(a * 34), ti   # the flick and settle
    return 0.0, None


def frame(f):
    t = f * DUR / 1000.0
    img = 0.03 + 0.05 * np.exp(-(((GX - 100) / 80) ** 2 + ((GY - 52) / 20) ** 2))   # table under a lamp
    img = np.where(GY > BASE + 0.5, 0.05 + 0.04 * np.exp(-((GX - 100) / 60) ** 2), img)
    lift = smoothstep(13.4, 14.8, t) * (1 - smoothstep(19.4, 19.95, t))
    oy = -60 * lift ** 1.5
    thumb = None
    for i in range(N):
        y = BASE - 0.6 * i + oy
        b, ti = bend(i, t)
        L = 34.0                                          # the curling free end
        pts = [(X0, y), (X1 - L, y)]
        for k in range(1, 9):
            u = k / 8
            ang = b * u ** 1.3
            px, py = pts[-1]
            pts.append((px + L / 8 * np.cos(ang), py - L / 8 * np.sin(ang)))
        c = Canvas(SS, 0.0); c.line(pts, 1.0, 0.75)
        v = 0.42 if i % 2 else 0.3
        img = np.where(c.raw() > 0.35, v, img)
        if i == N - 1:
            thumb = pts[-1]
        if ti is not None and t < ti and i > 0:
            thumb = pts[-1] if thumb is None else thumb
    # the paper band round the middle
    top = BASE - 0.6 * N + oy
    band = (GX > 88) & (GX < 110) & (GY > top - 0.6) & (GY < BASE + oy + 0.8)
    img = np.where(band, 0.55, img)
    # the gloved thumb pressing the curled ends, from the right
    if lift < 0.05 and 0.4 < t < 13.0:
        held = max(bend(N - 1, t)[0], 0)
        tx, ty = thumb
        hc = Canvas(SS, 0.0)
        capsule(hc, (tx + 1.5, ty - 1.5), (tx + 26, ty - 14 - 6 * held), 2.8, 5.5, 1.0)
        capsule(hc, (tx + 20, ty - 12), (tx + 52, ty - 4), 7.0, 9.0, 1.0)
        hm = hc.raw()
        img = img * (1 - hm) + hm * (0.05 + 0.32 * lit(hm, light=(-0.6, -0.7, 0.4), blur=2 * SS, base=1.0))
    out = downsample(np.clip(img, 0, 1), SS)
    lab = np.zeros((H, W), np.float32)
    draw_text(lab, "10K", 90, int(BASE - 0.6 * N + 1 - 60 * lift ** 1.5), v=1.0)
    out = np.where(lab > 0, 0.12, out)
    # heading out: a door opens on the right, a shadow crosses the light, it shuts
    door = smoothstep(15.4, 16.2, t) * (1 - smoothstep(18.0, 18.8, t))
    if door > 0:
        dw = 26 * door
        xs = np.arange(W)[None, :]
        slit = ((xs > 176 - dw) & (xs < 178)) * 0.75
        spill = np.clip(1 - (176 - dw - xs) / 70, 0, 1) * (xs < 176 - dw) * 0.12 * door
        sh = (abs(xs - (178 - dw * (smoothstep(16.4, 17.6, t)))) < 4) * (16.3 < t < 17.7)
        out = np.maximum(out * (1 - 0.6 * door), (slit + spill) * (1 - sh * 0.95) * np.ones((H, 1)))
    if t > 18.8:
        out *= 0.0 if t < 19.4 else smoothstep(19.4, 19.95, t)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("30_cash", frames, [DUR] * T)
