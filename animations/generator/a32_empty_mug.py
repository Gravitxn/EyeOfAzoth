"""#32 Gaze upon the torment of an empty coffee mug.
A single spotlight. The mug turns slowly on its plinth, showing every angle of its emptiness.
The ghost of coffee past rises from it as a wisp of steam, and fades. EMPTY. ...AGAIN."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, capsule

T, DUR, SS = 196, 102, 4
CX, TOP, BOT, R = 104.0, 22.0, 50.0, 12.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
ELL = 0.32                                        # rim ellipse squash (looking slightly down)


def handle(c, th, v):
    hx = np.sin(th)                               # -1..1 across the front
    x0 = CX + R * hx
    out = 9 * np.sin(th)
    pts = [(x0, TOP + 7), (x0 + out * 0.9, TOP + 8), (x0 + out * 1.1, TOP + 15), (x0 + out * 0.9, TOP + 21), (x0, TOP + 22)]
    for p0, p1 in zip(pts, pts[1:]):
        capsule(c, p0, p1, 2.0, 2.0, v)


def frame(f):
    t = f * DUR / 1000.0
    light = smoothstep(0.2, 1.8, t) * (1 - smoothstep(18.6, 19.9, t))
    th = 2 * np.pi * smoothstep(1.5, 15.0, t) + 0.9
    pool = np.exp(-(((GX - CX) / 34) ** 2 + ((GY - BOT - 1) / 5) ** 2))
    beam = np.exp(-((GX - CX) / (14 + 0.5 * GY)) ** 2) * 0.07 * (GY < BOT)
    img = (pool * 0.3 + beam) * light
    front = np.cos(th) > 0                         # handle in front of the body?
    hc = Canvas(SS, 0.0); handle(hc, th, 1.0); hm = hc.raw()
    if not front:
        img = np.where(hm > 0.5, 0.18 * light, img)
    # the body: a cylinder, lit from above-left
    u = np.clip((GX - CX) / R, -1, 1)
    inside_x = np.abs(GX - CX) < R
    body = inside_x & (GY > TOP) & (GY < BOT + ELL * R * np.sqrt(np.clip(1 - u ** 2, 0, 1)))
    cyl = 0.18 + 0.5 * np.clip(np.cos(np.arcsin(u) + 0.6), 0, 1) ** 1.5
    img = np.where(body, cyl * light, img)
    # rim and the empty inside, with the dried ring
    rim_d = ((GX - CX) / R) ** 2 + ((GY - TOP) / (R * ELL)) ** 2
    img = np.where(rim_d < 1.0, 0.55 * light, img)
    inner = ((GX - CX) / (R - 1.3)) ** 2 + ((GY - TOP) / ((R - 1.3) * ELL)) ** 2
    img = np.where(inner < 1.0, (0.05 + 0.08 * np.exp(-((np.sqrt(inner) - 0.75) / 0.06) ** 2)) * light, img)
    if front:
        img = np.where(hm > 0.5, (0.25 + 0.35 * (np.sin(th) < 0)) * light, img)
    # the ghost of coffee past: a wisp of steam that rises and sighs away
    g = smoothstep(5.0, 6.5, t) * (1 - smoothstep(9.0, 11.0, t))
    if g > 0:
        rise = (t - 5.0) * 5
        for k in range(3):
            yy = TOP - 2 - rise * 0.5 - k * 6
            xx = CX + 3 * np.sin(GY * 0.35 + t * 2 + k)
            w = np.exp(-(((GX - xx) / (1.6 + k * 0.6)) ** 2 + ((GY - yy) / 4) ** 2))
            img = np.maximum(img, w * 0.3 * g * (1 - k * 0.25))
    out = downsample(np.clip(img, 0, 1), SS)
    tl = np.zeros((H, W), np.float32)
    if 12.8 < t < 18.8:
        draw_text(tl, "EMPTY.", 30, 26, v=0.75 * smoothstep(12.8, 13.6, t) * (1 - smoothstep(18.0, 18.8, t)))
    if 15.2 < t < 18.8:
        draw_text(tl, "...AGAIN.", 136, 26, v=0.75 * smoothstep(15.2, 16.0, t) * (1 - smoothstep(18.0, 18.8, t)))
    return np.maximum(out, tl)


frames = [frame(f) for f in range(T)]
finish("32_empty_mug", frames, [DUR] * T)
