"""#15 Swirls of Jupiter, tastes of exploration.
A gas giant turning (time-lapse): bands at different speeds, a great storm, a moon and its
shadow crossing, a little probe drifting past in the foreground."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep

T, DUR, SS = 196, 102, 2
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
PX, PY, R = 118.0, 40.0, 50.0
rng = np.random.default_rng(15)

nx = (GX - PX) / R
ny = (GY - PY) / R
rr = nx * nx + ny * ny
inside = rr < 1
nz = np.sqrt(np.clip(1 - rr, 0, 1))
lat = np.arcsin(np.clip(ny, -1, 1))
lon0 = np.arctan2(nx, nz)
# lighting: sun up and to the left
L = np.array([-0.55, -0.35, 0.76]); L /= np.linalg.norm(L)
lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
limb = nz ** 0.35
# band structure by latitude
bands = 0.55 + 0.22 * np.cos(lat * 14) + 0.12 * np.cos(lat * 31 + 1.2) + 0.06 * np.cos(lat * 57)
band_id = np.floor((lat + 1.6) * 14 / np.pi)
turns = np.where(band_id % 3 == 0, 2, 1)          # some bands lap the others: whole turns per loop
stars = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.25, 0.8)) for _ in range(40)]


def frame(f):
    u = f / T
    lon = lon0 + 2 * np.pi * turns * u
    # turbulence along the bands (periodic in longitude, so it wraps cleanly)
    swirl = (0.10 * np.sin(lon * 6 + lat * 40 + np.sin(lon * 3) * 2) +
             0.07 * np.sin(lon * 11 - lat * 70) * np.cos(lat * 9))
    tex = bands + swirl * (0.6 + 0.4 * np.cos(lat * 14))
    # the great storm: an oval at -22 deg, riding with its band
    slon = (lon0 + 2 * np.pi * u + np.pi) % (2 * np.pi) - np.pi
    sd = (slon / 0.32) ** 2 + ((lat + 0.38) / 0.11) ** 2
    tex = np.where(sd < 1, 0.92 - 0.25 * sd, tex)
    tex = np.where((sd >= 1) & (sd < 1.5), tex * 0.55, tex)        # dark collar round the storm
    img = np.where(inside, tex * (0.12 + 0.9 * lam) * limb, 0.0)
    # moon crossing in front, with its shadow on the clouds
    mx = -20 + (W + 40) * u
    my = 20 + 6 * np.sin(np.pi * u)
    sh_x, sh_y = mx + 9, my + 5
    shadow = ((GX - sh_x) ** 2 + (GY - sh_y) ** 2 < 2.4 ** 2) & inside
    img = np.where(shadow, img * 0.1, img)
    moon = (GX - mx) ** 2 + (GY - my) ** 2 < 4.2 ** 2
    mlam = np.clip(((GX - mx) * L[0] + (GY - my) * L[1]) / 4.2 + 0.6, 0, 1)
    out_ = np.where(moon, 0.25 + 0.6 * mlam, img)
    # stars (not over the planet)
    for x, y, b in stars:
        xi, yi = int(x * SS), int(y * SS)
        if not inside[yi, xi]:
            out_[yi:yi + SS, xi:xi + SS] = np.maximum(out_[yi:yi + SS, xi:xi + SS], b)
    # the probe: dish, boom, panels; drifts left to right in the foreground, slowly tumbling
    c = Canvas(SS, 0.0)
    px = 30 + 40 * u
    py = 46 - 8 * u
    a = 0.4 * np.sin(2 * np.pi * u)
    def P(x, y):
        return (px + x * np.cos(a) - y * np.sin(a), py + x * np.sin(a) + y * np.cos(a))
    c.ellipse(*P(0, 0), 4.2, 4.2, 0.0)
    c.poly([P(-1, -4.5), P(3, 0), P(-1, 4.5)], 0.75)          # dish (side on)
    c.line([P(0, 0), P(-14, 0)], 0.5, 0.6)                     # boom
    c.poly([P(-6, -1), P(-9, -1), P(-9, -6), P(-6, -6)], 0.35)  # panels
    c.poly([P(-6, 1), P(-9, 1), P(-9, 6), P(-6, 6)], 0.35)
    c.ellipse(*P(-14, 0), 1.0, 1.0, 0.9)
    pm = c.raw()
    out_ = np.where(pm > 0, pm, out_)
    blink = (f % 20) < 2
    if blink:
        bx, by = P(-14, 0)
        out_ = np.maximum(out_, np.exp(-((GX - bx) ** 2 + (GY - by) ** 2) / 1.2))
    return np.clip(downsample(out_, SS), 0, 1)


frames = [frame(f) for f in range(T)]
finish("15_jupiter", frames, [DUR] * T, dither=True)
