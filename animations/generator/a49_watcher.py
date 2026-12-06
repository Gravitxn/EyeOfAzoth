"""#49 I watch over him as he sleeps. Keeping an eye on the window above.
A moonlit bedroom. He sleeps, breathing slow. In the dark corner, two eyes: ours, keeping watch.
Something rises into the window and spreads its fingers on the glass. Our eyes narrow and burn.
It thinks better of it, and sinks away. He never wakes."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, capsule

T, DUR, SS = 196, 102, 3
WX0, WY0, WX1, WY1 = 86.0, 4.0, 122.0, 27.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def frame(f):
    t = f * DUR / 1000.0
    breath = np.sin(2 * np.pi * t / 4.0)                  # five slow breaths per loop
    rise = smoothstep(7.4, 9.0, t) * (1 - smoothstep(13.6, 15.4, t))
    fingers = smoothstep(9.4, 10.0, t) * (1 - smoothstep(12.8, 13.4, t))
    guard = smoothstep(10.2, 10.6, t) * (1 - smoothstep(14.2, 15.0, t))
    img = 0.025 + 0.02 * (GY / H)                            # the dark room
    # window: night sky with the moon, cut by the mullions
    inwin = (GX > WX0) & (GX < WX1) & (GY > WY0) & (GY < WY1)
    moon = np.exp(-(((GX - 112) / 3.2) ** 2 + ((GY - 10) / 3.2) ** 2) ** 3)
    sky = 0.12 + 0.08 * (1 - (GY - WY0) / (WY1 - WY0)) + 0.8 * moon
    # the thing outside, rising into view: head and shoulders, then fingers on the glass
    sc = Canvas(SS, 0.0)
    hy = WY1 + 14 - 27 * rise
    sc.poly(spline([(96, WY1 + 20), (97, hy + 8), (101, hy + 1), (106, hy - 2), (111, hy + 1), (115, hy + 8), (116, WY1 + 20)], n=6), 1.0)
    for k in range(4):
        fx = 94 + k * 3.2
        capsule(sc, (fx + 2, WY1 + 2), (fx - 1 + k * 0.4, WY1 - 9 * fingers - 1), 0.7, 0.55, 1.0) if fingers > 0.05 else None
        fx2 = 112 + k * 3.2
        capsule(sc, (fx2, WY1 + 2), (fx2 + 1 - k * 0.4, WY1 - 9 * fingers - 1), 0.7, 0.55, 1.0) if fingers > 0.05 else None
    shape = sc.raw()
    sky = np.where(shape > 0.5, 0.01, sky * (1 - 0.35 * rise))
    for ex in (-2.2, 2.2):
        sky = np.maximum(sky, rise * 0.7 * np.exp(-(((GX - 106 - ex) / 0.6) ** 2 + ((GY - hy - 2) / 0.4) ** 2)) * inwin)
    img = np.where(inwin, sky, img)
    mull = inwin & ((np.abs(GX - (WX0 + WX1) / 2) < 0.7) | (np.abs(GY - (WY0 + WY1) / 2) < 0.7))
    frame_m = ((GX > WX0 - 2) & (GX < WX1 + 2) & (GY > WY0 - 2) & (GY < WY1 + 2)) & ~inwin
    img = np.where(mull | frame_m, 0.09, img)
    # curtains, stirring
    for side, x0 in ((-1, WX0 - 2), (1, WX1 + 2)):
        sway = 1.2 * np.sin(2 * np.pi * 0.3 * t + side)
        cur = (np.abs(GX - x0 - side * (3 + sway * GY / 30)) < 4) & (GY < 34)
        img = np.where(cur, 0.06 + 0.02 * np.sin(GX * 2.5), img)
    # moonlight falling onto the bed
    beam = ((GY > 30) & (np.abs(GX - 104 - (GY - 30) * 0.5) < 16 + (GY - 30) * 0.3)) * 0.12 * (1 - 0.6 * rise)
    # the bed and the sleeper (blanket rises and falls)
    bc = Canvas(SS, 0.0)
    bc.rect(30, 34, 36, 58, 1.0)                                         # headboard
    bc.poly(spline([(36, 52), (40, 44), (54, 43), (60, 45), (64, 42), (90, 40 - 1.3 * breath), (118, 42 - 0.6 * breath),
                    (150, 44), (166, 47), (168, 56), (36, 56)], n=8), 1.0)
    bm = bc.raw()
    bed = lit(bm, light=(0.3, -0.9, 0.4), blur=2 * SS, base=1.0, amb=0.25)
    img = img * (1 - bm) + bm * (0.05 + 0.18 * bed + beam * 1.5)
    head = Canvas(SS, 0.0); head.ellipse(48, 40.5 - 0.3 * breath, 5.2, 4.2, 1.0)
    hm = head.raw()
    img = img * (1 - hm) + hm * (0.07 + 0.15 * lit(hm, light=(0.5, -0.8, 0.4), blur=1.5 * SS, base=1.0))
    img = img + beam * (bm < 0.5) * (GY > 56)
    out = downsample(np.clip(img, 0, 1), SS)
    # our eyes, low in the near corner: half-closed, then wide and burning
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    blink = any(abs(t - b) < 0.12 for b in (3.0, 6.4, 17.5))
    open_ = 0.35 + 0.45 * guard
    for ex in (152.0, 160.0):
        e = np.exp(-(((xx - ex) / (1.8 - 0.3 * guard)) ** 2 + ((yy - 14) / (0.05 if blink else 0.6 * open_ + 0.1)) ** 2))
        out = np.maximum(out, e * (0.45 + 0.55 * guard))
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("49_watcher", frames, [DUR] * T)
