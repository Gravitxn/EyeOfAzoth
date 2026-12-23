"""#48 A drag of a cigarette. Then another...
The same dark profile as #22, but it's lit now. Each drag makes the ember flare and light the face;
a slow exhale rolls out in a curling cloud; a thin thread of smoke rises from the tip all the while."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, spline, lit, capsule

T, DUR, SS = 196, 102, 3
LOOP = T * DUR / 1000.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
HEAD = [(30, -5), (74, -5), (81, 5), (89, 16), (88.5, 20), (85, 22.5), (85.5, 26.5), (87, 28.5), (85.4, 30.6),
        (86.6, 32.6), (84, 37.5), (79, 41.5), (71, 44.5), (66, 56), (62, 70), (30, 70)]
hc = Canvas(SS, 0.0); hc.poly(spline(HEAD, n=8), 1.0)
HEADM = hc.raw()
FORM = lit(HEADM, light=(0.85, -0.2, 0.5), blur=2.5 * SS, base=1.0, amb=0.15)
TIP = (111.0, 33.0)
DRAGS = [(2.0, 4.0), (10.5, 12.5)]                 # inhale windows; exhale follows each
r = np.random.default_rng(48)
# smoke particles: (birth time, source, drift seed); looping, so ages wrap round the loop
PARTS = [(r.uniform(0, LOOP), "tip", r.random(3)) for _ in range(150)]
for a, b in DRAGS:
    PARTS += [(b + 0.4 + r.uniform(0, 1.8), "mouth", r.random(3)) for _ in range(90)]


def ember_level(t):
    e = 0.3
    for a, b in DRAGS:
        e += 0.7 * smoothstep(a, a + 0.6, t) * (1 - smoothstep(b - 0.2, b + 0.4, t))
    return e


def frame(f):
    t = f * DUR / 1000.0
    em = ember_level(t) * (0.9 + 0.1 * np.sin(2 * np.pi * 5 * t))
    fall = np.exp(-((GX - TIP[0]) ** 2 + (GY - TIP[1]) ** 2) / (2 * 20.0 ** 2))
    img = HEADM * (0.03 * smoothstep(20, 80, GX) + FORM * 0.75 * em * fall)
    cc = Canvas(SS, 0.0); capsule(cc, (86.5, 29.6), TIP, 1.2, 1.15, 1.0)
    cig = cc.raw()
    img = np.where(cig > 0.5, np.where(GX < 93, 0.18 + 0.25 * em, 0.3 + 0.35 * em), img)
    img = np.maximum(img, em * np.exp(-(((GX - TIP[0] - 0.4) / 1.3) ** 2 + ((GY - TIP[1]) / 1.1) ** 2)))
    img = np.maximum(img, em * 0.25 * np.exp(-(((GX - TIP[0]) / 5) ** 2 + ((GY - TIP[1]) / 4) ** 2)))
    out = downsample(np.clip(img, 0, 1), SS)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    smoke = np.zeros((H, W), np.float32)
    for born, src, s in PARTS:
        for age in ((t - born) % LOOP,):
            life = 3.5 if src == "tip" else 4.2
            if age > life:
                continue
            u = age / life
            if src == "tip":
                x = TIP[0] + 1.5 + 4 * np.sin(age * (1.5 + s[0]) + s[1] * 6) * u + 6 * u
                y = TIP[1] - 2 - age * 9
                rad, b = 0.45 + 1.6 * u, 0.13 * (1 - u)
            else:
                x = 88 + age * (14 + 8 * s[0]) + 3 * np.sin(age * 2 + s[1] * 6)
                y = 30 + 3 * (s[2] - 0.5) * age - age * (4 + 3 * s[1])
                rad, b = 0.8 + 3.2 * u, 0.12 * (1 - u) ** 1.3
            smoke += b * np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (2 * rad ** 2)))
    lit_smoke = np.clip(smoke, 0, 0.6) * (0.5 + 0.5 * np.exp(-((xx - TIP[0]) ** 2 + (yy - TIP[1]) ** 2) / 900))
    return np.clip(np.maximum(out, out + lit_smoke * 0.9), 0, 1)


frames = [frame(f) for f in range(T)]
finish("48_drag", frames, [DUR] * T, gamma=0.68)
