"""#28 It's just bread.
Lit like a horror film: a candle flickering, the camera creeping in. A knife saws off the end.
The slice falls. A long, tense pause. Did it... no. IT'S JUST BREAD."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, spline, lit, rot

T, DUR, SS = 196, 102, 4
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
CUTX = 134.0                                        # where the knife goes in
r = np.random.default_rng(28)
CRUMB = r.random((H * SS, W * SS)).astype(np.float32)


def zoom_pts(pts, z, breathe=0.0):
    cx, cy = 104.0, 44.0
    return [(cx + (x - cx) * z, cy + (y - cy) * z * (1 + breathe * (cy - y) / 20)) for x, y in pts]


def frame(f):
    t = f * DUR / 1000.0
    z = 1.0 + 0.22 * smoothstep(0.5, 12.0, t)
    breathe = 0.05 * np.sin(np.pi * smoothstep(15.0, 16.2, t))     # ...did it just
    candle = 0.8 + 0.12 * np.sin(2 * np.pi * 3.1 * t) + 0.08 * np.sin(2 * np.pi * 7.7 * t + 1)
    img = 0.02 + 0.05 * np.exp(-(((GX - 70) / 60) ** 2 + ((GY - 30) / 30) ** 2)) * candle
    # the board
    board = zoom_pts([(48, 48), (160, 48), (166, 55), (42, 55)], z)
    c = Canvas(SS, 0.0); c.poly(board, 1.0)
    bm = c.raw()
    img = np.where(bm > 0.5, (0.12 + 0.04 * np.sin(GY * 3.0 + np.sin(GX * 0.2) * 2)) * candle, img)
    # the loaf (left part) and the end slice
    cut = smoothstep(10.2, 12.2, t)
    fall = smoothstep(12.4, 13.2, t)
    loaf_pts = [(62, 48), (60, 40), (66, 31), (82, 25.5), (104, 24), (126, 25.5), (140, 31), (146, 40), (144, 48)]
    lp = spline(loaf_pts, n=8)
    c = Canvas(SS, 0.0); c.poly(zoom_pts(lp, z, breathe), 1.0)
    whole = c.raw()
    zcut = 104 + (CUTX - 104) * z
    left = whole * (GX < zcut) if cut >= 1 else whole
    slice_m = whole * (GX >= zcut) if cut >= 1 else np.zeros_like(whole)
    shade = lit(whole, light=(-0.8, -0.5, 0.4), blur=3 * SS, base=1.0, amb=0.15)
    crust = shade * 0.75 * candle
    # scoring on the top: three diagonal slashes
    for sx in (84, 100, 116):
        ax, ay = zoom_pts([(sx, 27)], z, breathe)[0]
        slash = np.exp(-(((GX - ax) - (GY - ay) * 0.9) / (0.7 * z)) ** 2) * (np.abs(GY - ay - 2) < 3.5 * z)
        crust = crust * (1 - 0.6 * slash * whole)
    img = img * (1 - left) + crust * left
    # exposed crumb on the cut face once the slice has fallen away
    if cut >= 1:
        face = (np.abs(GX - zcut) < 2.2 * z) & (whole > 0.5)
        img = np.where(face & (GX < zcut), (0.5 + 0.2 * (CRUMB > 0.7)) * candle * (GX < zcut), img)
        # the slice, tipping over to the right around its bottom corner
        ang = 1.45 * fall
        piv = zoom_pts([(145, 48)], z)[0]
        pts = [p for p in zoom_pts(lp, z, breathe) if p[0] >= zcut + 0.1]
        pts = [(zcut, zoom_pts([(CUTX, 28)], z)[0][1])] + pts + [(zcut, zoom_pts([(CUTX, 48)], z)[0][1])]
        pts = rot(pts, piv[0], piv[1], ang)
        cs = Canvas(SS, 0.0); cs.poly(pts, 1.0)
        sm = cs.raw()
        sl = lit(sm, light=(-0.8, -0.5, 0.4), blur=2 * SS, base=1.0, amb=0.3)
        val = np.where(fall > 0.6, (0.5 + 0.18 * (CRUMB > 0.72)) * candle, sl * 0.55 * candle)
        img = img * (1 - sm) + val * sm
    else:
        img = img * (1 - whole * (GX >= zcut)) + crust * whole * (GX >= zcut)
    # the knife: saws down through the loaf
    if 9.4 < t < 13.0:
        depth = smoothstep(9.6, 12.2, t)
        saw = 3.0 * np.sin(2 * np.pi * 2.2 * t) * (10.2 < t < 12.2)
        kx = zcut
        top = 4 + 22 * depth
        lift = smoothstep(12.3, 13.0, t) * 30
        kc = Canvas(SS, 0.0)
        kc.poly([(kx - 0.6, top - 2 - lift), (kx + 0.8, top - 2 - lift), (kx + 1.6, top - 34 - lift), (kx - 0.6, top - 34 - lift)], 1.0)
        km = kc.raw()
        sheen = 0.35 + 0.5 * np.exp(-((GY - (top - 14 - lift + saw)) / 3) ** 2)
        img = img * (1 - km) + km * sheen * candle
    out = downsample(np.clip(img, 0, 1), SS)
    if t > 16.4:
        n = int(np.clip((t - 16.6) * 10, 0, 16))
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, "IT'S JUST BREAD."[:n], 104 - 48, 57, v=0.8)
        out = np.maximum(out, tl)
    fade = smoothstep(0.0, 0.8, t) * (1 - smoothstep(19.2, 19.95, t))
    return out * fade


frames = [frame(f) for f in range(T)]
finish("28_bread", frames, [DUR] * T)
