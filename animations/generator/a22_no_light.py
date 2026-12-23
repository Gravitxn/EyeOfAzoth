"""#22 A cigarette quivers in the mouth, the flint won't light...
Close up, in the dark. A lighter comes up. Strike: sparks, nothing. Again. Again. A shake.
A weak flame catches for a second and dies. One last dry click. The sparks are the only light."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, capsule, rot

T, DUR, SS = 196, 102, 4
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
STRIKES = [3.0, 5.0, 7.2, 10.5, 12.0, 14.8]
FLAME = (12.0, 13.3)
HEAD = [(30, -5), (74, -5), (81, 5), (89, 16), (88.5, 20), (85, 22.5), (85.5, 26.5), (87, 28.5), (85.4, 30.6),
        (86.6, 32.6), (84, 37.5), (79, 41.5), (71, 44.5), (66, 56), (62, 70), (30, 70)]

hc = Canvas(SS, 0.0); hc.poly(spline(HEAD, n=8), 1.0)
HEADM = hc.raw()
FORM = lit(HEADM, light=(0.85, -0.2, 0.5), blur=2.5 * SS, base=1.0, amb=0.15)    # shaped for light from the right


def sparks(t):
    pts = []
    for k, s0 in enumerate(STRIKES):
        a = t - s0
        if 0 <= a < 0.5:
            r = np.random.default_rng(220 + k)
            n = 4 if k == 5 else 14
            for _ in range(n):
                vx, vy = r.uniform(-14, 26), r.uniform(-36, -6)
                life = r.uniform(0.15, 0.45)
                if a < life:
                    pts.append((115 + vx * a, 31 + vy * a + 60 * a * a, 1 - a / life))
    return pts


def frame(f):
    t = f * DUR / 1000.0
    quiver = 0.6 * np.sin(2 * np.pi * 7.3 * t) * np.sin(2 * np.pi * 1.9 * t) + 0.3 * np.sin(2 * np.pi * 13 * t)
    tip = (112.0, 33.5 + quiver * 0.8)
    # hand: rises, holds under the tip, shakes the lighter, falls away
    rise = smoothstep(0.2, 1.6, t) * (1 - smoothstep(15.8, 17.4, t))
    shake = np.sin(2 * np.pi * 6 * t) * 3.5 * (8.0 < t < 9.6)
    lx, ly = 116.0, 40.0 + (1 - rise) * 34 + shake
    thumb = 0.0
    for s0 in STRIKES:
        thumb = max(thumb, np.exp(-((t - s0) / 0.06) ** 2))
    flame = 0.0
    if FLAME[0] < t < FLAME[1]:
        u = (t - FLAME[0]) / (FLAME[1] - FLAME[0])
        flame = smoothstep(0, 0.1, u) * (1 - smoothstep(0.75, 1.0, u)) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t) * np.sin(2 * np.pi * 4 * t))
    sp = sparks(t)
    light = min(1.0, 0.06 + 0.9 * flame + 0.45 * len(sp) / 14)
    # the face: barely there, until something lights it from the right
    fall = np.exp(-((GX - 114) ** 2 + (GY - 34) ** 2) / (2 * 24.0 ** 2))
    img = HEADM * (0.035 * smoothstep(20, 80, GX) + FORM * 1.1 * light * fall)
    # cigarette from the lips, quivering
    cc = Canvas(SS, 0.0)
    capsule(cc, (86.5, 29.6), tip, 1.2, 1.15, 1.0)
    cig = cc.raw()
    filt = (GX < 93)
    img = np.where(cig > 0.5, np.where(filt, 0.25 + 0.3 * light, 0.42 + 0.45 * light), img)
    ember = 0.0
    if t > 12.6 and t < 14.4:                                      # it nearly catches
        ember = smoothstep(12.6, 13.0, t) * (1 - smoothstep(13.3, 14.4, t)) * 0.8
    img = np.maximum(img, ember * np.exp(-(((GX - tip[0]) / 1.2) ** 2 + ((GY - tip[1]) / 1.0) ** 2)))
    # the lighter and the hand holding it
    lc = Canvas(SS, 0.0)
    body = rot([(lx - 3, ly - 1), (lx + 3, ly - 1), (lx + 3, ly + 10), (lx - 3, ly + 10)], lx, ly, -0.08)
    lc.poly(body, 1.0)
    lighter = lc.raw()
    hand = Canvas(SS, 0.0)
    hand.poly(spline([(lx - 4.5, ly + 3), (lx + 1, ly + 2.5), (lx + 5.5, ly + 4.5), (lx + 6.5, ly + 12), (lx + 9, ly + 30),
                      (lx - 7, ly + 30), (lx - 6.5, ly + 12)], n=6), 1.0)
    capsule(hand, (lx + 5.5, ly + 5), (lx + 2.5 - 1.5 * thumb, ly - 1.4 + 2.2 * thumb), 1.7, 1.5, 1.0)   # thumb on the wheel
    hm = hand.raw()
    hshade = lit(hm, light=(0.2, -0.9, 0.5), blur=2 * SS, base=1.0, amb=0.2)
    img = np.where(lighter > 0.5, 0.18 + 0.6 * light * smoothstep(lx - 1, lx + 2, GX), img)
    img = np.where(hm > 0.5, 0.04 + hshade * 0.7 * light, img)
    # flame: a small teardrop above the lighter
    if flame > 0:
        fh = 6.5 * flame
        fl = np.exp(-(((GX - lx - 0.3 * np.sin(t * 40)) / (1.4 + 0.25 * (GY - ly + fh) / fh)) ** 2 + ((GY - (ly - 1 - fh * 0.45)) / (fh * 0.55)) ** 2))
        img = np.maximum(img, np.clip(fl * 1.4 * flame, 0, 1))
    for x, y, b in sp:
        img = np.maximum(img, b * np.exp(-(((GX - x) / 0.8) ** 2 + ((GY - y) / 0.8) ** 2)))
    return downsample(np.clip(img, 0, 1), SS)


frames = [frame(f) for f in range(T)]
finish("22_no_light", frames, [DUR] * T, gamma=0.68)
