"""#14 A bio-organic weapon floats in a glass vat.
Lab tank, bubbles, cables; the specimen curls and drifts... and at one point its eye opens."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, draw_text

T, DUR, SS = 196, 102, 3
LOOP = T * DUR / 1000.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS
CX = 104.0
TX0, TX1, TY0, TY1 = CX - 26, CX + 26, 7, 58     # tank glass
rng = np.random.default_rng(14)
bubbles = [(rng.uniform(TX0 + 3, TX1 - 3), rng.uniform(0, 1), int(rng.integers(1, 4)), rng.uniform(0.4, 1.0)) for _ in range(16)]


def frame(f):
    t = f * DUR / 1000.0
    ph = 2 * np.pi * f / T
    bob = 1.6 * np.sin(ph) + 0.5 * np.sin(3 * ph + 1)
    sway = 0.06 * np.sin(2 * ph + 0.4)
    img = np.zeros((H * SS, W * SS), np.float32)

    # back wall lab panels with little lights
    bg = Canvas(SS, 0.0)
    for x0 in (30, 150):
        bg.rect(x0, 14, x0 + 28, 48, 0.07)
        for k in range(4):
            bg.rect(x0 + 4, 18 + k * 7, x0 + 22, 20 + k * 7, 0.12)
    img = np.maximum(img, bg.raw())
    for i, (lx, ly) in enumerate([(54, 18), (54, 25), (176, 32), (176, 39), (54, 39)]):
        on = ((f // (6 + i * 3)) + i) % 3 != 0
        if on:
            img = np.maximum(img, 0.85 * np.exp(-((GX - lx) ** 2 + (GY - ly) ** 2) / 0.6))

    # liquid glow inside the tank (brighter at the bottom where the light is)
    inside = (GX > TX0) & (GX < TX1) & (GY > TY0 + 3) & (GY < TY1)
    caustic = 0.04 * np.sin(GX * 0.9 + ph * 2) * np.sin(GY * 0.7 - ph * 3)
    liquid = 0.05 + 0.11 * ((GY - TY0) / (TY1 - TY0)) + caustic * 0.6
    img = np.where(inside, liquid, img)

    # the specimen: curled body, oversized head, trailing tendrils
    cy = 32 + bob
    sp = Canvas(SS, 0.0)
    body = [(CX - 6, cy - 6), (CX + 3, cy - 10), (CX + 9, cy - 6), (CX + 10, cy + 2), (CX + 6, cy + 9), (CX - 2, cy + 11),
            (CX - 8, cy + 7), (CX - 10, cy + 1)]
    pts = [(CX + (x - CX) * np.cos(sway) - (y - cy) * np.sin(sway), cy + (x - CX) * np.sin(sway) + (y - cy) * np.cos(sway)) for x, y in body]
    sp.poly(spline(pts), 1.0)
    sp.ellipse(CX + 3, cy - 9, 7.0, 6.0, 1.0)                    # big domed head
    sp.ellipse(CX + 7.5, cy - 6.5, 3.2, 2.6, 1.0)                # jaw / snout
    for k in range(5):                                           # spine ridges down the back
        a = 3.6 + k * 0.42
        sp.ellipse(CX + 1 + 10.5 * np.cos(a), cy + 1 + 10.5 * np.sin(a) * 0.95, 1.6, 1.6, 1.0)
    # an arm curled up towards the face, three long claws
    sh = (CX + 6, cy + 1)
    hand = (CX + 12 + 0.8 * np.sin(ph * 2), cy - 2 + 0.6 * np.sin(ph * 2 + 1))
    sp.line([sh, (CX + 13, cy + 5), hand], 1.0, 2.2)
    for k in range(3):
        sp.line([hand, (hand[0] + 3.2 + k * 0.4, hand[1] - 2.8 + k * 1.6)], 1.0, 0.7)
    for k in range(4):                                           # tendrils
        a = 1.9 + k * 0.35
        x0, y0 = CX - 4 + k * 2, cy + 9
        ptsT = [(x0 + np.cos(a) * s_ * 6 + 1.5 * np.sin(ph * 2 + k + s_ * 2), y0 + s_ * 6) for s_ in np.linspace(0, 1.6, 6)]
        sp.line(spline(ptsT, closed=False, n=4), 1.0, 1.4 - k * 0.2)
    m = sp.raw()
    Z = 1.45                                                     # scale the specimen up to fill the tank
    sx_ = np.clip((((GX - CX) / Z + CX) * SS).astype(int), 0, W * SS - 1)
    sy_ = np.clip((((GY - cy) / Z + cy) * SS).astype(int), 0, H * SS - 1)
    m = m[sy_, sx_] * inside
    flesh = lit(m, (-0.3, 0.8, 0.5), blur=2.0 * SS, base=0.66, amb=0.3)    # lit from below by the tank light
    from scipy.ndimage import binary_erosion
    outline = (m > 0.5) & ~binary_erosion(m > 0.5, iterations=SS)
    mottle = 0.07 * np.sin(GX * 1.3 + 2 * np.sin(GY * 0.9)) * np.sin(GY * 1.1 + GX * 0.4)
    img = np.where(m > 0.5, flesh + mottle * m, img)
    # an exposed heart in its chest, beating (about 50 bpm, whole beats per loop)
    beat = np.sin(np.pi * ((f * 17 / T) % 1.0)) ** 8
    hx, hy = CX + 2.5 * Z, cy + 2.5 * Z
    heart = np.exp(-(((GX - hx) / (2.2 + 0.5 * beat)) ** 2 + ((GY - hy) / (2.0 + 0.5 * beat)) ** 2))
    img = np.where(m > 0.5, img * (1 - 0.5 * (heart > 0.3)) + heart * (0.35 + 0.6 * beat) * (heart > 0.3), img)
    img = np.where(outline, img * 0.35, img)
    # its eye: closed slit... opens at 11 s, stares, closes at 16 s
    op = smoothstep(11.0, 11.6, t) * (1 - smoothstep(15.6, 16.4, t))
    ex, ey = CX + 5.2 * Z, cy - 9.0 * Z
    socket = np.exp(-(((GX - ex) / 2.4) ** 2 + ((GY - ey) / 1.7) ** 2))
    img = np.where(m > 0.5, img * (1 - 0.75 * socket), img)               # a deep dark socket
    lid = np.exp(-(((GX - ex) / 1.8) ** 2 + ((GY - ey) / 0.3) ** 2))
    img = np.where(m > 0.5, np.maximum(img, 0.3 * lid * (1 - op)), img)   # closed: a pale seam
    if op > 0:
        eye = np.exp(-(((GX - ex) / 1.8) ** 2 + ((GY - ey) / (0.2 + 1.2 * op)) ** 2))
        img = np.maximum(img, (eye > 0.45) * 1.0)
        img = np.where((np.abs(GX - ex - 0.2) < 0.4) & (np.abs(GY - ey) < 1.0 * op) & (eye > 0.45), 0.0, img)   # slit pupil
        # a heartbeat ripple through the liquid
        ring = np.exp(-((np.sqrt((GX - CX) ** 2 + (GY - cy) ** 2) - (t - 11.0) % 1.2 * 30) / 1.0) ** 2) * 0.12
        img = np.where(inside & (m < 0.5), img + ring * op, img)

    # bubbles
    for bx, ph0, k, b in bubbles:
        u = (ph0 + k * t / LOOP * 2) % 1.0
        y = TY1 - 2 - u * (TY1 - TY0 - 6)
        x = bx + 0.8 * np.sin(u * 12 + bx)
        rr = 0.5 + 0.5 * b
        d = np.sqrt((GX - x) ** 2 + (GY - y) ** 2)
        img = np.where(inside & (np.abs(d - rr) < 0.35), 0.7, img)

    # glass: frame, highlights, top cap and pipes, base
    gl = Canvas(SS, 0.0)
    gl.rect(TX0 - 3, TY0 - 4, TX1 + 3, TY0 + 3, 0.3)              # cap
    gl.rect(TX0 - 5, TY1, TX1 + 5, TY1 + 6, 0.24)                  # base
    gl.rect(TX0 - 1, TY0 + 3, TX0 + 1, TY1, 0.45)                  # glass edges
    gl.rect(TX1 - 1, TY0 + 3, TX1 + 1, TY1, 0.3)
    gl.rect(TX0 + 4, TY0 + 5, TX0 + 5, TY1 - 4, 0.6)               # highlight streak
    for px in (CX - 10, CX + 8):                                   # pipes into the ceiling
        gl.rect(px, 0, px + 3, TY0 - 4, 0.2)
    gm = gl.raw()
    img = np.where(gm > 0, gm, img)
    # cables from the cap down to the specimen
    cb = Canvas(SS, 0.0)
    cb.line(spline([(CX - 6, TY0 + 3), (CX - 9, cy - 18 + bob * 0.3), (CX - 2, cy - 12)], closed=False, n=6), 0.25, 0.7)
    cb.line(spline([(CX + 8, TY0 + 3), (CX + 12, cy - 16 + bob * 0.3), (CX + 7, cy - 13)], closed=False, n=6), 0.25, 0.7)
    cm = cb.raw()
    img = np.where(cm > 0, np.maximum(img * 0.4, cm), img)
    out = downsample(np.clip(img, 0, 1), SS)
    # label plate on the base
    draw_text(out, "B-07", CX - 11, TY0 - 3, v=0.75)
    return out


frames = [frame(f) for f in range(T)]
finish("14_vat", frames, [DUR] * T, dither=True)
