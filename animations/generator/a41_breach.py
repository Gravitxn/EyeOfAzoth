"""#41 Breach. What symbol is that...?
Alarm beacons sweep a containment bay. CONTAINMENT BREACH flashes. On the sealed vault door,
something is scratching a symbol from the inside, stroke by stroke, and it glows. (Original symbol.)"""
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, spline

T, DUR, SS = 196, 102, 3
DX, DY, DR = 104.0, 36.0, 23.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
th = np.linspace(0, 2 * np.pi, 40)
STROKES = [
    [(DX + 13 * np.cos(a), DY + 13 * np.sin(a)) for a in np.linspace(-1.8, 3.6, 30)],            # a broken ring
    [(DX - 11, DY + 8), (DX, DY - 12), (DX + 11, DY + 8), (DX - 11, DY + 8)],                     # a triangle
    [(DX, DY - 17), (DX, DY + 16)],                                                               # a stake through it
    [(DX - 4, DY + 1), (DX, DY - 2), (DX + 4, DY + 1), (DX, DY + 3.5), (DX - 4, DY + 1)],          # an eye at its heart
    [(DX - 17, DY - 4), (DX - 20, DY - 8)], [(DX + 17, DY - 4), (DX + 20, DY - 8)], [(DX, DY + 19), (DX + 3, DY + 22)],
]
TIMES = [(5.0, 6.6), (6.9, 8.3), (8.6, 9.3), (9.8, 11.0), (11.4, 11.7), (11.9, 12.2), (12.4, 12.7)]


def partial(pts, u):
    pts = np.array(pts, np.float32)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    L = seg.sum() * u
    out = [tuple(pts[0])]
    for p0, p1, s in zip(pts, pts[1:], seg):
        if L <= 0:
            break
        k = min(1.0, L / s)
        out.append(tuple(p0 + (p1 - p0) * k)); L -= s
    return out


def frame(f):
    t = f * DUR / 1000.0
    c = Canvas(SS, 0.0)
    c.rect(0, 0, W, H, 0.05)
    c.rect(0, 56, W, 64, 0.08)                                        # floor
    c.ellipse(DX, DY, DR + 3, DR + 3, 0.12)                           # door frame
    c.ellipse(DX, DY, DR, DR, 0.2)                                    # the door
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):           # bolts round the rim
        c.ellipse(DX + (DR - 3) * np.cos(a), DY + (DR - 3) * np.sin(a), 1.1, 1.1, 0.32)
    for x in (30, 178):                                               # hazard pillars
        for k in range(8):
            c.poly([(x - 5, k * 8), (x + 5, k * 8 + 4), (x + 5, k * 8 + 8), (x - 5, k * 8 + 4)], 0.18)
    img = c.raw()
    # the beacons' sweeping light
    for bx, ph in ((44.0, 0.0), (164.0, np.pi)):
        a = 2 * np.pi * 0.9 * t + ph
        sweep = bx + 120 * np.cos(a)
        bright = np.exp(-((GX - sweep) / 22) ** 2) * (0.5 + 0.5 * np.sin(a)) * 0.35
        img = img * (1 + 2.2 * bright) + bright * 0.12
        flash = 0.5 + 0.5 * np.sin(a)
        img = np.maximum(img, flash * np.exp(-(((GX - bx) / 2.2) ** 2 + ((GY - 4) / 1.6) ** 2)))
    # the symbol, scratched from the inside, glowing
    sc = Canvas(SS, 0.0)
    for pts, (t0, t1) in zip(STROKES, TIMES):
        u = smoothstep(t0, t1, t) if t < 18.4 else 1.0
        if u > 0:
            sc.line(partial(pts, u), 1.0, 1.1)
    sym = sc.raw()
    fade = 1 - smoothstep(18.4, 19.8, t)
    pulse = 0.75 + 0.25 * np.sin(2 * np.pi * 1.3 * t)
    glow = gaussian_filter(sym, 2.2 * SS) * 1.6
    img = np.maximum(img, (sym * 0.95 + glow * 0.4) * pulse * fade)
    out = downsample(np.clip(img, 0, 1), SS)
    tl = np.zeros((H, W), np.float32)
    if (f // 4) % 2 == 0 and (t < 4.6 or t > 13.4):
        draw_text(tl, "CONTAINMENT BREACH", 104 - 54, 58, v=0.95)
    if 13.4 < t < 18.4 and (f // 4) % 2 == 1:
        draw_text(tl, "UNKNOWN GLYPH", 104 - 39, 58, v=0.7)
    return np.maximum(out, tl)


frames = [frame(f) for f in range(T)]
finish("41_breach", frames, [DUR] * T)
