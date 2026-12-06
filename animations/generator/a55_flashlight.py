"""#55 Flashlight corridor. (Corridor series: survival-horror mood, original scene.)
Only the torch beam shows anything. Stains, pipes. Someone standing at the far end; the beam swings
onto them and they're gone, leaving words on the wall. The torch dies. Two eyes, very close, in the dark.
The torch comes back on. Nothing there."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, lit, capsule

T, DUR, SS = 196, 102, 3
VX, VY, F = 104.0, 30.0, 52.0
CAMH, HW, ZEND = 1.6, 1.3, 9.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
r = np.random.default_rng(55)
STAINS = [(r.choice([-1, 1]), r.uniform(1.5, 8), r.uniform(0.3, 2.2), r.uniform(0.2, 0.6)) for _ in range(14)]


def scene(cz, bob):
    def P(x, y, z):
        d = max(z - cz, 0.2)
        return (VX + F * x / d, VY + F * (CAMH - y) / d + bob)
    c = Canvas(SS, 0.0)
    zs = np.linspace(ZEND, cz + 0.25, 50)
    for z0, z1 in zip(zs, zs[1:]):
        zm = (z0 + z1) / 2 - cz
        v = 0.1 + 0.28 * np.clip(1.5 / zm, 0, 1)
        c.poly([P(-HW, 0, z0), P(HW, 0, z0), P(HW, 0, z1), P(-HW, 0, z1)], v * 0.8)
        c.poly([P(-HW, 0, z0), P(-HW, 2.6, z0), P(-HW, 2.6, z1), P(-HW, 0, z1)], v)
        c.poly([P(HW, 0, z0), P(HW, 2.6, z0), P(HW, 2.6, z1), P(HW, 0, z1)], v * 0.9)
        c.poly([P(-HW, 2.6, z0), P(HW, 2.6, z0), P(HW, 2.6, z1), P(-HW, 2.6, z1)], v * 0.5)
    c.poly([P(-HW, 0, ZEND), P(HW, 0, ZEND), P(HW, 2.6, ZEND), P(-HW, 2.6, ZEND)], 0.32)
    for side, z, y, s in STAINS:                                  # damp stains on the walls
        if z > cz + 0.4:
            a, b = P(side * HW, y, z), P(side * HW, y + s, z + s * 0.6)
            c.poly([a, (a[0], b[1]), b, (b[0], a[1])], 0.1)
    for y in (2.2, 2.35):                                          # pipes along the right wall
        c.line([P(HW - 0.02, y, cz + 0.5), P(HW - 0.02, y, ZEND)], 0.35, 1.0)
    return c.raw(), P


def frame(f):
    t = f * DUR / 1000.0
    cz = keyframes(t, [(0.0, 0.0), (2.0, 0.0), (8.0, 2.2), (20.0, 2.2)])
    bob = 0.7 * np.sin(2 * np.pi * 1.6 * t) * (2.0 < t < 8.0)
    img, P = scene(cz, bob)
    # where the torch points (screen coords)
    bx, by = keyframes(t, [(0.0, (104, 34)), (2.4, (104, 36)), (3.6, (60, 30)), (5.0, (70, 40)), (6.4, (150, 24)),
                           (7.8, (140, 34)), (8.8, (112, 30)), (9.2, (104, 28)), (11.0, (104, 28)), (11.6, (98, 30)),
                           (16.6, (104, 32)), (20.0, (104, 34))])
    bx += 1.5 * np.sin(2 * np.pi * 2.3 * t) * (9.2 < t < 12.4)   # shaking hands
    torch = smoothstep(0.3, 0.4, t) * (1 - smoothstep(12.6, 12.7, t)) + smoothstep(16.6, 16.7, t)
    for a, b in ((0.5, 0.65), (0.9, 1.0), (12.1, 12.25), (12.4, 12.5), (19.5, 19.6)):
        if a < t < b:
            torch *= 0.2                                           # flicker
    if t > 19.7:
        torch = 0.0
    spot = np.exp(-(((GX - bx) / 22) ** 2 + ((GY - by) / 16) ** 2) ** 1.4)
    img = img * (0.03 + 1.1 * spot) * torch
    # the figure at the far end, until the beam lands on it
    if 7.8 < t < 9.25:
        fx, fy = P(0.15, 0.0, ZEND - 0.3)
        s = F / (ZEND - 0.3 - cz)
        fc = Canvas(SS, 0.0)
        capsule(fc, (fx, fy - 0.9 * s), (fx, fy - 1.45 * s), 0.18 * s, 0.2 * s, 1.0)
        fc.ellipse(fx, fy - 1.62 * s, 0.12 * s, 0.14 * s, 1.0)
        capsule(fc, (fx - 0.06 * s, fy - 0.9 * s), (fx - 0.07 * s, fy), 0.07 * s, 0.06 * s, 1.0)
        capsule(fc, (fx + 0.06 * s, fy - 0.9 * s), (fx + 0.07 * s, fy), 0.07 * s, 0.06 * s, 1.0)
        fm = fc.raw()
        img = np.where(fm > 0.5, 0.01 + 0.04 * spot * torch, img)
    out = downsample(np.clip(img, 0, 1), SS)
    # what's written where they stood
    if t > 9.25:
        wx, wy = P(0.0, 1.2, ZEND)
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, "BEHIND YOU", wx - 29, wy - 3, v=1.0)
        spot_px = np.exp(-(((np.arange(W)[None, :] - bx) / 22) ** 2 + ((np.arange(H)[:, None] - by) / 16) ** 2) ** 1.4)
        out = np.where(tl > 0, out * 0.25 + 0.0, out)
    # in the dark: two eyes, very close
    if 13.4 < t < 16.4:
        yy, xx = np.mgrid[0:H, 0:W]
        k = smoothstep(13.4, 14.4, t) * (1 - smoothstep(16.1, 16.4, t))
        blink = 15.2 < t < 15.35
        for ex in (84.0, 124.0):
            e = np.exp(-(((xx - ex) / 4.0) ** 2 + ((yy - 30) / (0.3 if blink else 2.2)) ** 2))
            out = np.maximum(out, e * 0.5 * k)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("55_flashlight", frames, [DUR] * T)
