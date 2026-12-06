"""#34 Grassy hill, views of the sea. I'll be home soon.
Dusk. The sun sinks into the sea, the water glitters, grass sways on the hill, two birds pass.
A light comes on in a far-off cottage window. I'LL BE HOME SOON."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, spline

T, DUR, SS = 196, 102, 3
HOR = 30.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
SUNX = 136.0
r = np.random.default_rng(34)
BLADES = [(r.uniform(0, W), r.uniform(0.7, 1.3), r.uniform(0, 6)) for _ in range(150)]


def hill_y(x):
    return 41 + 9 * np.exp(-((x - 30) / 60) ** 2) * -1 + 0.004 * (x - 60) ** 2 * 0.3 + 3 * np.sin(x * 0.03)


def frame(f):
    t = f * DUR / 1000.0
    sun_y = HOR - 6 + 7 * (t / 20)                              # sinks a little over the loop
    sky = 0.04 + 0.26 * np.exp(-(HOR - GY) / 12) + 0.18 * np.exp(-(((GX - SUNX) / 40) ** 2 + ((GY - HOR) / 14) ** 2))
    img = np.where(GY < HOR, sky, 0.0)
    # clouds: long thin streaks drifting slowly (wrap once per loop)
    for k, (cy, w, v) in enumerate(((10, 50, 0.1), (16, 70, 0.13), (22, 40, 0.16))):
        cx = (40 + k * 60 + W * (f / T) * (k + 1)) % (W + 80) - 40
        img += np.exp(-(((GX - cx) / w) ** 2 + ((GY - cy) / 1.2) ** 2)) * v * (GY < HOR)
    sun = np.clip((4.6 - np.sqrt((GX - SUNX) ** 2 + (GY - sun_y) ** 2)) * 2, 0, 1) * (GY < HOR)
    img = np.maximum(img, sun * 0.95)
    # sea with a glittering path towards the sun
    sea = (GY >= HOR)
    d = GY - HOR
    path = np.exp(-((GX - SUNX) / (5 + d * 1.6)) ** 2)
    glit = (np.sin(GX * 1.3 + np.sin(GY * 2.1) * 3 + t * 5 + GY * 7) > 0.75) * (np.sin(GY * 5 + t * 2) > 0)
    img = np.where(sea, 0.07 + 0.05 * np.exp(-d / 6) + path * (0.15 + 0.6 * glit), img)
    # distant headland with a cottage
    head = (GY > HOR - 5 + 0.0009 * (GX - 40) ** 2) & (GX < 95) & (GY < HOR + 0.5)
    img = np.where(head, 0.06, img)
    cot = (GX > 50) & (GX < 56) & (GY > HOR - 6) & (GY < HOR - 3)
    roof = (GY > HOR - 8 + np.abs(GX - 53) * 0.7) & (GY <= HOR - 6) & (np.abs(GX - 53) < 3.6)
    img = np.where(cot | roof, 0.1, img)
    lamp = smoothstep(9.0, 9.4, t) * (1 - smoothstep(19.2, 19.8, t))
    win = (GX > 54) & (GX < 55.4) & (GY > HOR - 5.2) & (GY < HOR - 4)
    img = np.where(win, 0.1 + 0.85 * lamp, img)
    img = np.maximum(img, lamp * 0.15 * np.exp(-(((GX - 54.7) / 2) ** 2 + ((GY - HOR + 4.6) / 2) ** 2)))
    # foreground hill with a rim of light, and swaying grass
    hy = 46 + 10 * ((GX - 150) / 140) ** 2 - 2 * np.sin(GX * 0.05)
    hill = GY > hy
    img = np.where(hill, 0.04 + 0.12 * np.exp(-(GY - hy) / 1.2), img)
    out = downsample(np.clip(img, 0, 1), SS)
    c = Canvas(SS, 0.0)
    for x, s, ph in BLADES:
        base = 46 + 10 * ((x - 150) / 140) ** 2 - 2 * np.sin(x * 0.05)
        if base > H:
            continue
        lean = 1.6 * np.sin(2 * np.pi * 0.5 * t + x * 0.04 + ph * 0.3) * s
        c.line([(x, base + 1), (x + lean * 0.4, base - 2.5 * s), (x + lean, base - 4.5 * s)], 1.0, 0.45)
    gm = downsample(c.raw(), SS)
    out = np.maximum(out, gm * 0.22)
    # two birds crossing
    for k in range(2):
        bx = 210 - (t - 3) * 14 - k * 9
        by = 12 + k * 3 + np.sin(t * 2 + k)
        flap = np.sin(2 * np.pi * 2.5 * t + k)
        for dx in (-2, -1, 1, 2):
            yy = int(by - abs(dx) * 0.6 * flap)
            xx = int(bx + dx)
            if 0 <= xx < W and 0 <= yy < H:
                out[yy, xx] = 0.02
    if 12.6 < t < 18.6:
        tl = np.zeros((H, W), np.float32)
        s = "I'LL BE HOME SOON."
        draw_text(tl, s, 104 - len(s) * 3, 54, v=0.8 * smoothstep(12.6, 13.6, t) * (1 - smoothstep(17.6, 18.6, t)))
        out = np.maximum(out, tl)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("34_grassy_hill", frames, [DUR] * T)
