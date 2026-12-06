"""#17 A spinning top. Will it fall, or will it stand?
It hums along steadily, then starts to wobble wider and wider... and we cut away before we know."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, spline, lit

T, DUR, SS = 196, 102, 4
TABLE = 55.0
K = 1.55                          # size of the top
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS

# profile of the top: (height above the tip, radius), tip at 0
PROFILE = [(0, 0.0), (2, 2.2), (5, 6.5), (8, 11.0), (10.5, 12.5), (12.5, 12.0), (14, 9.0),
           (15.5, 4.0), (16.5, 2.0), (23, 1.6), (24, 1.9), (24.6, 0.0)]
PROFILE = [(a * K, b * K) for a, b in PROFILE]


def body(cx, tip_y, tilt, spin, wob):
    """Mask of the top plus a stripe pattern that slides round as it spins."""
    hs = np.array([p[0] for p in PROFILE]); rs = np.array([p[1] for p in PROFILE])
    c = Canvas(SS, 0.0)
    ca, sa = np.cos(tilt), np.sin(tilt)
    def P(h, x):                     # (height, sideways) in the top's frame -> screen
        return (cx + x * ca + h * sa, tip_y - h * ca + x * sa)
    left = [P(h, -r) for h, r in zip(hs, rs)]
    right = [P(h, r) for h, r in zip(hs, rs)][::-1]
    c.poly(left + right, 1.0)
    mask = c.raw()
    # coordinates in the top's own frame, to paint the stripes
    dx, dy = GX - cx, GY - tip_y
    u = dx * ca + dy * sa            # sideways
    h = dx * sa - dy * ca            # height
    r = np.interp(h, hs, rs) + 1e-3
    s = np.clip(u / r, -1, 1)
    ang = np.arcsin(s) + spin        # angle round the axis of the visible front face
    stripes = 0.5 + 0.5 * np.cos(6 * ang)
    band = smoothstep(9.6 * K, 10.4 * K, h) * (1 - smoothstep(12.8 * K, 13.4 * K, h))      # bright rim band
    shade = lit(mask, light=(-0.55, -0.7, 0.5), blur=2.6, base=1.0, amb=0.25)
    val = shade * (0.42 + 0.36 * stripes * (h > 3 * K) * (h < 15 * K)) + band * mask * 0.28
    # glint that stays put while the body turns underneath it
    glint = np.exp(-(((u + r * 0.45) / 1.2) ** 2 + ((h - 11.5 * K) / (4 * K)) ** 2)) * mask
    return np.clip(val + glint * 0.5 * (0.7 + 0.3 * wob), 0, 1), mask


def frame(f):
    t = f * DUR / 1000.0
    grow = smoothstep(10.5, 17.8, t)                       # wobble widening
    amp = np.radians(2.5 + 17 * grow ** 1.6)
    prec = 2 * np.pi * (0.9 + 0.5 * grow) * t              # precession: the lean goes round
    tilt = amp * np.sin(prec)
    wob = np.cos(prec)
    drift = 6 * grow * np.sin(prec * 0.5)
    cx = W / 2 + drift
    spin = 2 * np.pi * (2.15 - 0.9 * grow) * t             # slows a little as it tires
    # table: a dark surface going back to a faint edge
    img = np.zeros((H * SS, W * SS), np.float32)
    back = (GY > TABLE - 12) * (0.05 + 0.08 * smoothstep(TABLE - 12, H, GY))
    lamp = np.exp(-(((GX - W / 2) / 70) ** 2 + ((GY - TABLE) / 22) ** 2))
    img += back * (0.4 + 0.9 * lamp)
    # shadow and a faint reflection
    shx = cx + 8 * np.sin(tilt) + 5
    shadow = np.exp(-(((GX - shx) / (11 + 3 * abs(np.sin(tilt)))) ** 2 + ((GY - TABLE - 0.6) / 1.6) ** 2))
    img *= 1 - 0.85 * shadow
    top, mask = body(cx, TABLE, tilt, spin, wob)
    refl = np.flipud(top)[:, :]                             # mirror below the table line
    shift = int((H * SS - 2 * TABLE * SS))
    refl = np.roll(refl, shift, axis=0) * (GY > TABLE) * 0.12 * np.exp(-(GY - TABLE) / 4)
    img = np.maximum(img, refl)
    img = img * (1 - mask) + top
    # the motion hum: faint arcs around the rim
    out = downsample(np.clip(img, 0, 1), SS)
    # the cut: black just as it tips, then back in to a steady spin
    if t > 17.9:
        out = out * 0.0
        if t > 18.9:
            out = downsample(np.clip(frame_raw(0.0), 0, 1), SS) * smoothstep(18.9, 19.95, t)
    return out


def frame_raw(t):
    prec = 2 * np.pi * 0.9 * t
    tilt = np.radians(2.5) * np.sin(prec)
    img = np.zeros((H * SS, W * SS), np.float32)
    back = (GY > TABLE - 12) * (0.05 + 0.08 * smoothstep(TABLE - 12, H, GY))
    lamp = np.exp(-(((GX - W / 2) / 70) ** 2 + ((GY - TABLE) / 22) ** 2))
    img += back * (0.4 + 0.9 * lamp)
    shadow = np.exp(-(((GX - (W / 2 + 5)) / 11) ** 2 + ((GY - TABLE - 0.6) / 1.6) ** 2))
    img *= 1 - 0.85 * shadow
    top, mask = body(W / 2, TABLE, tilt, 0.0, 1.0)
    refl = np.roll(np.flipud(top), int(H * SS - 2 * TABLE * SS), axis=0) * (GY > TABLE) * 0.12 * np.exp(-(GY - TABLE) / 4)
    img = np.maximum(img, refl)
    return img * (1 - mask) + top


frames = [frame(f) for f in range(T)]
finish("17_spinning_top", frames, [DUR] * T)
