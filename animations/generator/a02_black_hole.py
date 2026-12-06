"""#2 Stars orbit a black hole. Gravitational lensing, accretion disk.

Lensing uses the point-mass lens equation  beta = theta * (1 - thetaE^2 / |theta|^2):
every screen pixel (theta) looks up the sky at beta. Distant stars drift
behind the hole and smear into arcs; orbiting stars that pass behind it
flare into an Einstein ring. The disk's far side is bent up over the top
of the shadow, the classic look.
"""
import numpy as np
from oled import W, H, downsample, finish

SS = 3                      # supersampling
T = 196                     # frames
DUR = 102                   # ms per frame -> ~20 s loop
CX, CY = W / 2, H / 2 + 1.0
THETA_E = 13.0              # Einstein radius for the distant sky (output px)
R_SHADOW = 8.3
THETA_H = 8.0               # lensing strength used for the disk's far-side halo
COS_I = 0.17                # disk inclination (0 = edge-on)
R_IN, R_OUT = 10.0, 25.0
P = 312.0                   # sky texture period in px; drifts one period per loop

rng = np.random.default_rng(7)

# screen coordinates (output px, relative to the hole), supersampled
ys, xs = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
x = (xs + 0.5) / SS - CX
y = (ys + 0.5) / SS - CY
r2 = x * x + y * y
r = np.sqrt(r2) + 1e-6

# ---------- distant sky (periodic in x) ----------
TEX_H = 100.0
tw, th = int(P * SS), int(TEX_H * SS)
ty, tx = np.mgrid[0:th, 0:tw].astype(np.float32)
sky = np.zeros((th, tw), np.float32)
# faint nebula: sum of cosines with whole-number x frequencies so it tiles
for _ in range(14):
    kx = rng.integers(1, 6)
    ky = rng.uniform(0.5, 3.0)
    ph1, ph2 = rng.uniform(0, 2 * np.pi, 2)
    sky += np.cos(2 * np.pi * kx * tx / tw + ph1) * np.cos(2 * np.pi * ky * ty / th + ph2)
sky = np.clip((sky - sky.mean()) / (sky.std() * 3) + 0.05, 0, 0.32) * 0.0
# stars
n_stars = 230
sx = rng.uniform(0, tw, n_stars)
sy = rng.uniform(0, th, n_stars)
sb = np.clip(rng.pareto(2.2, n_stars) * 0.25 + 0.25, 0.25, 1.0)
for px_, py_, b in zip(sx, sy, sb):
    sig = SS * (0.45 + 0.35 * b)
    x0, x1 = int(px_ - 4 * sig), int(px_ + 4 * sig) + 1
    y0, y1 = max(0, int(py_ - 4 * sig)), min(th, int(py_ + 4 * sig) + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    g = b * np.exp(-((xx - px_) ** 2 + (yy - py_) ** 2) / (2 * sig * sig))
    sky[yy, xx % tw] = np.maximum(sky[yy, xx % tw], g)

# lens map for the sky (static)
k = 1.0 - THETA_E ** 2 / r2
bx, by = x * k, y * k
by_idx = np.clip(((by + TEX_H / 2) * SS).astype(int), 0, th - 1)
# magnification brightens the lensed sky a little near the ring
mag = np.clip(1.0 / np.abs(1 - (THETA_E ** 4) / (r2 * r2)), 1, 3.0)
sky_gain = 0.75 + 0.25 * mag

# ---------- accretion disk emission ----------
# (m, k) pairs are whole numbers so the pattern returns to its start each loop
comps = []
for _ in range(16):
    kk = int(rng.integers(3, 12))
    rc = rng.uniform(R_IN, R_OUT)
    turns = max(1, int(round(kk * 2.2 * (R_IN / rc) ** 1.5)))  # inner parts spin faster
    comps.append((kk, turns, rc, rng.uniform(2.0, 5.0), rng.uniform(0, 2 * np.pi), rng.uniform(0.15, 0.4)))


def disk_emission(rr, phi, t):
    base = (R_IN / np.maximum(rr, R_IN)) ** 1.3
    edge = np.clip((rr - R_IN) / 1.5, 0, 1) * np.clip((R_OUT - rr) / 5.0, 0, 1)
    tex = np.ones_like(rr)
    for kk, turns, rc, w, ph, a in comps:
        env = np.exp(-((rr - rc) / w) ** 2)
        tex += a * env * np.cos(kk * phi - 2 * np.pi * turns * t / T + ph + 0.35 * rr)
    return np.clip(base * edge * tex, 0, 1.2)


def doppler(xx, rr):
    # left side moves toward us: brighter
    return 1.0 - 0.55 * (xx / np.maximum(rr, 1e-3))


# direct image of the disk plane
Xd, Yd = x, y / COS_I
rd = np.sqrt(Xd ** 2 + Yd ** 2)
phid = np.arctan2(Yd, Xd)
in_disk = (rd > R_IN - 1) & (rd < R_OUT + 1)
near = Yd > 0                 # lower half on screen = in front of the hole
cover = np.clip((rd - (R_IN - 0.5)), 0, 1) * np.clip((R_OUT + 0.5 - rd), 0, 1)

# halo: far side of the disk bent over the top (primary) and under (secondary)
rho = r
src_r_top = rho - THETA_H ** 2 / rho
top = (y < 0)
src_r_bot = rho - (THETA_H * 0.55) ** 2 / rho
halo_phi = np.arctan2(-np.abs(y), x)   # map to the far half of the disk

shadow = np.clip((r - R_SHADOW) * 1.5, 0, 1)            # 0 inside the hole
photon_ring = np.exp(-((r - (R_SHADOW + 0.7)) / 0.55) ** 2) * 0.75

# ---------- orbiting stars ----------
orbiters = [  # radius, inclination (deg), whole orbits per loop, phase, brightness
    (44.0, 89.6, 1, 0.3, 1.0),
    (30.0, 87.0, 2, 2.2, 0.9),
    (62.0, 88.0, 1, 3.9, 0.9),
]


def star_layer(t):
    """Returns (behind_sky, front) contributions for this frame."""
    behind = np.zeros_like(x)
    front = np.zeros_like(x)
    for R, inc, n, ph, b in orbiters:
        a = ph + 2 * np.pi * n * t / T
        inc = np.radians(inc)
        px_ = R * np.cos(a)
        depth = R * np.sin(a) * np.sin(inc)          # > 0 means behind the hole
        py_ = R * np.sin(a) * np.cos(inc) * -1.0
        sig = 0.9
        if depth > 0:
            s = np.clip(depth / R, 0, 1)
            te2 = THETA_E ** 2 * s
            kk = 1.0 - te2 / r2
            gx, gy = x * kk, y * kk
            behind += b * np.exp(-((gx - px_) ** 2 + (gy - py_) ** 2) / (2 * sig * sig))
        else:
            front += b * np.exp(-((x - px_) ** 2 + (y - py_) ** 2) / (2 * sig * sig))
    return behind, front


frames = []
for t in range(T):
    shift = P * t / T
    bx_idx = (((bx + shift) * SS).astype(int)) % tw
    img = sky[by_idx, bx_idx] * sky_gain

    behind, front = star_layer(t)
    img = np.maximum(img, np.clip(behind * sky_gain, 0, 1))

    # direct far side of the disk (behind the hole)
    e_d = disk_emission(rd, phid, t) * doppler(Xd, rd) * cover
    img = np.where(in_disk & ~near, np.maximum(img, e_d * 0.8), img)

    # lensed halo
    e_top = disk_emission(src_r_top, halo_phi, t) * doppler(x, rho)
    e_top = e_top * ((src_r_top > R_IN - 1) & (src_r_top < R_OUT + 1)) * top
    e_bot = disk_emission(src_r_bot, halo_phi, t) * doppler(x, rho)
    e_bot = e_bot * ((src_r_bot > R_IN - 1) & (src_r_bot < R_OUT * 0.6)) * (~top) * 0.35
    img = np.maximum(img, e_top * 0.62)
    img = np.maximum(img, e_bot)

    # the hole itself
    img = img * shadow + photon_ring * shadow

    # near side of the disk passes in front
    nd = in_disk & near
    img = np.where(nd, img * (1 - cover) + e_d * cover, img)

    img = np.maximum(img, front)
    frames.append(downsample(np.clip(img, 0, 1), SS))

finish("02_black_hole", frames, [DUR] * T, gamma=0.9)
