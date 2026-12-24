"""#57 My shadow waved first.
Late. One street lamp, a brick wall, somebody waiting. They check their watch. Behind them, their
shadow doesn't. It waves. They look round and it stands perfectly still. They wave, to be polite.
The shadow takes off a hat that nobody is wearing."""
import numpy as np
from scipy.ndimage import gaussian_filter
import human
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, lit

T, DUR, SS = 196, 102, 3
KERB = 57.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
PX, SX = 80.0, 124.0                                       # the person, and their shadow on the wall
row = np.floor(GY / 4.0)
MORTAR = ((GY % 4.0) < 0.6) | (((GX + (row % 2) * 5) % 10.0) < 0.6)
r = np.random.default_rng(57)
TONE = r.uniform(0.85, 1.15, (20, 30))[np.clip(row, 0, 19).astype(int), np.clip((GX + (row % 2) * 5) // 10, 0, 29).astype(int)]
MOTHS = [(r.uniform(0, 6), r.uniform(3, 7), int(r.integers(3, 7))) for _ in range(4)]
STILL = (0.03, 0.10)


def arm(t, keys):
    return keyframes(t, keys)


def frame(f):
    t = f * DUR / 1000.0
    buzz = 0.55 if (4.5 < t < 4.6 or 4.75 < t < 4.82) else 1.0
    light = np.exp(-(((GX - 104) / 62) ** 2 + ((GY - 26) / 34) ** 2)) * buzz
    wall = (0.34 * TONE * np.where(MORTAR, 0.55, 1.0)) * light + 0.015
    breathe = 0.01 * np.sin(2 * np.pi * t / 4)
    # the shadow: moves when it shouldn't, and freezes when it's looked at
    wave = 0.32 * np.sin(2 * np.pi * 1.6 * t)
    up = smoothstep(5.4, 6.0, t) * (1 - smoothstep(9.0, 9.12, t))
    hat = smoothstep(14.6, 15.2, t); lift = keyframes(t, [(14.6, 0), (15.6, 0), (16.2, 1), (17.4, 1), (18.0, 0)])
    sw = (0.09 + up * (2.42 + wave), 0.03 + up * 0.25, 0.0)
    if hat > 0:                                           # hand to the brim, then up
        sw = (0.09 + hat * (2.21 + 0.30 * lift), 0.03 + hat * (1.76 - 0.42 * lift), 0.0)
    sc = Canvas(SS, 0.0); sh = 45.0
    d = human.front(sc, SX, KERB - 1.0, sh, tilt=-0.20 * lift, arms=((0.09, 0.03, 0.0), sw), coat=True)
    if hat > 0:                                           # it was always wearing one, apparently
        hx, hy = d["head"]; k = smoothstep(14.6, 15.0, t)
        hx += 1.2 * lift; hy += -2.3 - 6.0 * lift
        sc.rect(hx - 5.6 * k, hy - 0.1, hx + 5.6 * k, hy + 1.1, 1.0)
        sc.poly([(hx - 3.3 * k, hy + 0.3), (hx + 3.3 * k, hy + 0.3), (hx + 2.9 * k, hy - 4.6 * k), (hx - 2.9 * k, hy - 4.6 * k)], 1.0)
    shadow = gaussian_filter(sc.raw(), 0.55 * SS)
    img = wall * (1 - 0.88 * shadow * buzz)
    # pavement
    pave = GY > KERB - 1
    img = np.where(pave, (0.10 + 0.20 * np.exp(-((GX - 100) / 46) ** 2)) * buzz * (1 - 0.25 * (np.abs((GX - 104) % 26) < 0.5)), img)
    # the person: checks their watch, waits, turns, waves back
    turned = 9.3 < t < 18.3
    watch = smoothstep(1.4, 2.0, t) * (1 - smoothstep(3.4, 4.0, t))
    hello = smoothstep(12.0, 12.5, t) * (1 - smoothstep(14.0, 14.5, t))
    jolt = -1.2 * np.exp(-((t - 15.3) / 0.12) ** 2)
    pc = Canvas(SS, 0.0); ph = 38.0
    if turned:                                            # looking back at the wall
        arms = ((0.05 + hello * (1.95 + 0.30 * np.sin(2 * np.pi * 1.7 * t)), 0.12 + 0.45 * hello), STILL)
        human.side(pc, PX, KERB + 1.5 + jolt, ph, arms=arms, coat=True, lean=0.03 + 0.3 * breathe)
    else:                                                 # facing the road; lifts a wrist to check the time
        human.front(pc, PX, KERB + 1.5, ph, tilt=-0.16 * watch + breathe, coat=True,
                    arms=((0.09, 0.03, 0.0), (0.09 + 0.22 * watch, 0.03 - 1.95 * watch, 0.15 * watch)))
    m = pc.raw()
    body = 0.02 + 0.95 * lit(m, light=(-0.8, -0.6, 0.22), blur=1.2 * SS, base=1.0, amb=0.02) ** 2.0 * buzz
    img = img * (1 - m) + body * m
    # the lamp, top left, with its moths
    img = np.where((np.abs(GX - 44) < 0.8) & (GY > 6), 0.10, img)
    img = np.where((np.abs(GY - 6) < 0.8) & (GX > 43) & (GX < 56), 0.12, img)
    img = np.maximum(img, buzz * np.exp(-(((GX - 55) / 3.2) ** 2 + ((GY - 8.2) / 1.3) ** 2)))
    img = img + 0.10 * buzz * np.exp(-(((GX - 57) / 14) ** 2 + ((GY - 10) / 9) ** 2))
    out = downsample(np.clip(img, 0, 1), SS)
    for ph, rad, k in MOTHS:
        a = 2 * np.pi * k * f / T * 2 + ph
        x, y = 55 + rad * np.cos(a) * 1.3, 10 + rad * 0.6 * np.sin(a * 1.0 + ph)
        if 0 <= y < H:
            out[int(y), int(x)] = max(out[int(y), int(x)], 0.75)
    return np.clip(out, 0, 1) * smoothstep(-0.05, 0.5, t) * (1 - smoothstep(19.3, 19.95, t))


frames = [frame(f) for f in range(T)]
finish("57_shadow", frames, [DUR] * T)
