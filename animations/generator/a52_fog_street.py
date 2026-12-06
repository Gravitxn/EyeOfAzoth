"""#52 Fog street. (Corridor series: survival-horror mood, original scene.)
Walking down a street lost in thick fog. Ash drifts down. The radio in your pocket starts to
crackle... a shape in the fog ahead. Static. It's gone."""
import numpy as np
from oled import W, H, downsample, finish, smoothstep, draw_text

T, DUR, SS = 196, 102, 2
F = 70.0
CX, CY = W / 2, H / 2 - 2
PZ = 16.0                         # the street repeats every 16 m; we walk exactly that far per loop
FOG = 0.21
hs, ws = H * SS, W * SS
yy, xx = np.mgrid[0:hs, 0:ws].astype(np.float32)
U = ((xx + 0.5) / SS - CX) / F
V = (CY - (yy + 0.5) / SS) / F
rng = np.random.default_rng(52)
ash = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.4, 1.0), int(rng.integers(1, 3)), rng.uniform(0, 6.3)) for _ in range(32)]
# building heights per 4 m block, each side (periodic over PZ)
heights_L = [3.2, 5.0, 2.6, 4.2]
heights_R = [4.6, 2.8, 5.4, 3.0]


def frame(f):
    t = f * DUR / 1000.0
    u = f / T
    zc = PZ * u
    cam_y = 0.0 + 0.04 * np.abs(np.sin(2 * np.pi * 9 * u))          # footsteps
    INF = 1e9
    # ground (y = -1.6)
    tg = np.where(V < -1e-4, (-1.6 - cam_y) / np.minimum(V, -1e-4), INF)
    # facades at x = -5 and +5
    tl = np.where(U < -1e-4, -5.0 / np.minimum(U, -1e-4), INF)
    tr = np.where(U > 1e-4, 5.0 / np.maximum(U, 1e-4), INF)
    # do the facade hits fall below the roofline?
    def roof_ok(tt, hts):
        z = (zc + tt) % PZ
        blk = np.clip((z // 4).astype(int), 0, 3)
        hy = np.array(hts)[blk]
        y = cam_y + V * tt
        return (y < hy - 1.6) & (tt < INF), z, y
    okL, zL, yL = roof_ok(tl, heights_L)
    okR, zR, yR = roof_ok(tr, heights_R)
    tl = np.where(okL, tl, INF)
    tr = np.where(okR, tr, INF)
    tt = np.minimum(np.minimum(tg, tl), tr)
    hit_g = (tg <= tl) & (tg <= tr) & (tg < INF)
    hit_w = ~hit_g & (tt < INF)
    # ground: asphalt, a dashed centre line, kerbs, pavement
    gx_ = U * tg
    gz = (zc + tg) % PZ
    ground = np.where(np.abs(gx_) < 3.0, 0.16, 0.24)
    ground = np.where((np.abs(gx_) > 3.0) & (np.abs(gx_) < 3.15), 0.34, ground)
    ground = np.where((np.abs(gx_) < 0.07) & ((gz % 4) < 2), 0.36, ground)
    ground = np.where((np.abs(gx_) > 3.15) & ((gz % 1.6) < 0.05), 0.18, ground)       # paving slabs
    # facades: dark walls, darker windows, a door now and then
    zf = np.where(tl < tr, zL, zR)
    yf = np.where(tl < tr, yL, yR)
    win = (((zf % 4) % 1.6) > 0.5) & (((zf % 4) % 1.6) < 1.3) & (((yf + 1.6) % 1.4) > 0.6) & (yf > -0.6)
    wall = np.where(win, 0.06, 0.2)
    wall = np.where((((zf % 8) > 5.2) & ((zf % 8) < 6.2)) & (yf < 0.4), 0.08, wall)
    obj = np.where(hit_g, ground, np.where(hit_w, wall, FOG))
    d = np.where(tt < INF, tt, 60.0)
    fogf = 1 - np.exp(-d / 5.5)
    img = obj * (1 - fogf) + FOG * fogf
    # a torch pool on the road just ahead
    torch = np.exp(-((U * tg / 1.4) ** 2 + ((tg - 3.2) / 2.0) ** 2)) * hit_g
    img = img + 0.22 * torch * (1 - fogf)
    # telephone poles every 8 m on the left
    for k in range(-1, 4):
        pz = (8 * k + 6) - (zc % 8)
        if pz < 0.6:
            continue
        px = CX + F * (-3.6) / pz
        top = CY - F * (5.0 - 1.6 - cam_y) / pz
        bot = CY - F * (-1.6 - cam_y) / pz
        w = max(0.6, 0.18 * F / pz)
        fo = 1 - np.exp(-pz / 5.5)
        m = (np.abs((xx + 0.5) / SS - px) < w / 2) & ((yy + 0.5) / SS > top) & ((yy + 0.5) / SS < bot)
        img = np.where(m, 0.08 * (1 - fo) + FOG * fo, img)
    # the figure: stands in the road, closer each step, only between 8.5 s and 15.6 s
    if 8.5 < t < 15.6:
        fz = 17.5 - zc
        fx = 0.5
        top = CY - F * (0.15 - cam_y) / fz
        bot = CY - F * (-1.6 - cam_y) / fz
        cxp = CX + F * fx / fz
        hgt = bot - top
        X = (xx + 0.5) / SS
        Y = (yy + 0.5) / SS
        head = ((X - cxp) / (hgt * 0.09)) ** 2 + ((Y - top - hgt * 0.09) / (hgt * 0.1)) ** 2 < 1
        body = (np.abs(X - cxp) < hgt * (0.13 - 0.03 * (Y - top) / hgt)) & (Y > top + hgt * 0.17) & (Y < bot - hgt * 0.42)
        legs = (np.abs(np.abs(X - cxp) - hgt * 0.05) < hgt * 0.035) & (Y >= bot - hgt * 0.42) & (Y < bot)
        arm = (np.abs(X - cxp - hgt * 0.16) < hgt * 0.03) & (Y > top + hgt * 0.2) & (Y < top + hgt * 0.62)
        fig = head | body | legs | arm
        fo = 1 - np.exp(-fz / 5.5)
        appear = smoothstep(8.5, 10.0, t)
        img = np.where(fig, img * (1 - appear) + (0.05 * (1 - fo) + FOG * fo * 0.75) * appear, img)
    out = downsample(np.clip(img, 0, 1), SS)
    # ash drifting down
    for x0, y0, b, k, ph in ash:
        y = (y0 + H * k * u * 2) % H
        x = (x0 + 3 * np.sin(2 * np.pi * k * u * 2 + ph) - 10 * u * k) % W
        xi, yi = int(x), int(y)
        out[yi, xi] = max(out[yi, xi], 0.55 + 0.35 * b)
    # the radio: crackles as the figure nears, a burst of static when it vanishes
    level = smoothstep(7.0, 15.4, t) * (1 - smoothstep(15.7, 16.4, t))
    burst = 15.4 < t < 15.75
    r = np.random.default_rng(f)
    if burst:
        out = out * 0.3 + r.random((H, W)).astype(np.float32) * 0.8
    elif level > 0.05:
        n = r.random((H, W)).astype(np.float32)
        out = np.where(n > 1 - 0.012 * level, np.maximum(out, n), out)
    # radio readout, bottom left (inside the clear zone)
    draw_text(out, "RADIO", 28, 54, v=0.35 + 0.5 * level)
    for i in range(6):
        hbar = int(1 + r.random() * 6 * level) if level > 0.05 else 1
        out[61 - hbar:61, 62 + i * 3:64 + i * 3] = 0.4 + 0.5 * level
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("52_fog_street", frames, [DUR] * T, dither=True)
