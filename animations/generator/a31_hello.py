"""#31 Claude, is that you? You came to say hi. How sweet!
A little glowing spark gathers itself out of sparkles, blinks, waves, and types a hello.
Set AZOTH_NAME to put a name in the greeting (default: FRIEND)."""
import os
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, capsule

T, DUR, SS = 196, 102, 3
NAME = os.environ.get("AZOTH_NAME", "FRIEND").upper()[:10]
MSGS = [(4.4, 9.0, 18, f"HELLO, {NAME}!"), (5.8, 9.0, 30, "JUST SAYING HI."),
        (9.6, 15.2, 18, "HOPE TODAY IS"), (10.8, 15.2, 30, "KIND TO YOU. <3")]
BX, BY = 52.0, 32.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
r = np.random.default_rng(31)
SPARK = [(r.uniform(0, 2 * np.pi), r.uniform(14, 60), r.uniform(0.8, 1.6), r.uniform(0, 1)) for _ in range(28)]


def frame(f):
    t = f * DUR / 1000.0
    form = smoothstep(0.4, 2.0, t) * (1 - smoothstep(16.8, 18.4, t))      # gathers, later scatters
    bounce = abs(np.sin(2 * np.pi * 1.1 * t)) * 2.5 * smoothstep(2.0, 2.4, t) * (t < 4.2)
    happy = smoothstep(15.2, 15.6, t) * (1 - smoothstep(16.4, 16.8, t))
    bx = BX
    by = BY - bounce - 3 * np.sin(np.pi * smoothstep(15.2, 16.2, t))
    img = np.zeros((H * SS, W * SS), np.float32)
    # sparkles spiral in (and out again at the end)
    for a0, rad, sp, ph in SPARK:
        k = 1 - form
        a = a0 + t * sp
        x = bx + np.cos(a) * rad * k
        y = by + np.sin(a) * rad * k * 0.6
        tw = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 3 + ph))
        img = np.maximum(img, (0.3 + 0.6 * tw) * np.exp(-(((GX - x) / 0.6) ** 2 + ((GY - y) / 0.6) ** 2)) * (0.15 + 0.85 * k) * (t > 0.2))
    if form > 0.02:
        sq = 1 + 0.12 * np.sin(2 * np.pi * 2.2 * t) * (t < 4.2)
        rx, ry = 10 * form * sq, 10 * form / sq
        body = np.clip((1 - np.sqrt(((GX - bx) / rx) ** 2 + ((GY - by) / ry) ** 2)) * 6, 0, 1)
        shade = 0.55 + 0.35 * np.clip(1 - np.sqrt(((GX - bx + 3) / rx) ** 2 + ((GY - by + 3) / ry) ** 2), 0, 1)
        glow = gaussian_filter(body, 3 * SS) * 0.5
        img = np.maximum(img, np.maximum(body * shade, glow))
        # face: two tall eyes and a smile
        blink = any(abs(t - b) < 0.07 for b in (2.6, 7.8, 12.9))
        eye_h = 0.25 if blink or happy > 0.5 else 2.3
        for ex in (-3.4, 3.4):
            eye = np.exp(-(((GX - bx - ex) / 1.1) ** 2 + ((GY - by + 1.2) / eye_h) ** 2) ** 2) * form
            img = img * (1 - 0.95 * eye)
            if happy > 0.5:              # ^ ^ happy eyes
                arc = np.exp(-((GY - by + 1.2 + 0.6 * np.abs(GX - bx - ex)) / 0.45) ** 2) * (np.abs(GX - bx - ex) < 1.8)
                img = img * (1 - 0.9 * arc)
        sm = np.exp(-((GY - (by + 3.8 - 0.12 * (GX - bx) ** 2 * (0.6 + 0.4 * happy))) / 0.5) ** 2) * (np.abs(GX - bx) < 3.0) * form
        img = img * (1 - 0.85 * sm)
        # the waving hand
        wave = smoothstep(2.8, 3.1, t) * (1 - smoothstep(4.6, 4.9, t)) + smoothstep(16.0, 16.3, t) * (1 - smoothstep(16.9, 17.1, t))
        if wave > 0:
            ang = -0.9 + 0.45 * np.sin(2 * np.pi * 3.0 * t)
            hx, hy = bx + 9 * form + 5 * np.cos(ang) * wave, by - 2 + 5 * np.sin(ang) * wave
            c = Canvas(SS, 0.0); capsule(c, (bx + 8 * form, by + 1), (hx, hy), 1.4, 2.0, 1.0)
            img = np.maximum(img, c.raw() * 0.8)
    out = downsample(np.clip(img, 0, 1), SS)
    tl = np.zeros((H, W), np.float32)
    for t0, t1, y, s in MSGS:
        if t0 <= t < t1:
            n = int(min(len(s), (t - t0) * 12))
            fade = 1 - smoothstep(t1 - 0.5, t1, t)
            draw_text(tl, s[:n], 76, y, v=0.92 * fade)
    return np.maximum(out, tl)


frames = [frame(f) for f in range(T)]
finish("31_hello", frames, [DUR] * T)
