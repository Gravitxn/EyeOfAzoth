"""#20 A bartender offers a word of advice...
Polishing a glass under a low lamp. He sets it down, looks up, and leans in:
"TAKE THE LONG WAY / HOME TONIGHT." Then he slides a drink across and goes back to polishing."""
import numpy as np
from oled import (W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, spline, lit, capsule, ik2)

T, DUR, SS = 196, 102, 4
CX = 104.0
COUNTER = 45.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
LAMP = np.clip(0.3 + 1.1 * np.exp(-(((GX - CX) / 60) ** 2 + ((GY + 6) / 40) ** 2)), 0, 1.25)
LINE1, LINE2 = "TAKE THE LONG WAY", "HOME TONIGHT."


def backdrop():
    c = Canvas(SS, 0.0)
    r = np.random.default_rng(4)
    for y0 in (17.0, 33.0):                                  # two shelves of bottles
        c.rect(20, y0, 188, y0 + 1.2, 0.22)
        x = 22.0
        while x < 186:
            w = r.uniform(3.5, 6); hgt = r.uniform(8, 13); nk = r.uniform(1.2, 1.8)
            if not (CX - 26 < x < CX + 22):                 # he hides the middle of the shelves
                v = r.uniform(0.12, 0.3)
                c.poly(spline([(x, y0), (x + w, y0), (x + w, y0 - hgt * 0.62), (x + w / 2 + nk, y0 - hgt * 0.8),
                               (x + w / 2 + nk * 0.6, y0 - hgt), (x + w / 2 - nk * 0.6, y0 - hgt),
                               (x + w / 2 - nk, y0 - hgt * 0.8), (x, y0 - hgt * 0.62)], n=4), v)
                c.rect(x + w * 0.62, y0 - hgt * 0.6, x + w * 0.8, y0 - 1.5, v + 0.25)   # glass highlight
            x += w + r.uniform(1.5, 3.5)
    return c.raw()


BACK = backdrop()


def pose(t):
    # hand targets: (x, y) for left hand (holding the glass) and right hand (cloth)
    polish = 2 * np.pi * 1.25 * t
    rest_l = (CX - 6.0, 37.5)
    rest_r = (CX + 4 + 3.2 * np.cos(polish), 34.5 + 2.0 * np.sin(polish))
    k_set = smoothstep(6.6, 7.6, t) * (1 - smoothstep(17.6, 18.8, t))
    lean = keyframes(t, [(0, 0.0), (7.6, 0.0), (8.4, 1.0), (16.0, 1.0), (16.6, 0.4), (18.6, 0.0), (20, 0.0)])
    look = keyframes(t, [(0, 0.0), (7.4, 0.0), (8.0, 1.0), (16.2, 1.0), (17.8, 0.0), (20, 0.0)])
    slide = smoothstep(15.6, 16.4, t) * (1 - smoothstep(17.0, 17.6, t))
    lh = (rest_l[0] * (1 - k_set) + (CX - 12) * k_set, rest_l[1] * (1 - k_set) + (COUNTER - 1) * k_set)
    rh = (rest_r[0] * (1 - k_set) + (CX + 12 + 14 * slide) * k_set, rest_r[1] * (1 - k_set) + (COUNTER - 1) * k_set)
    talk = 0.0
    if 8.6 < t < 15.2:
        talk = abs(np.sin(2 * np.pi * 5.5 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t))
    return lh, rh, lean, look, talk, k_set


def frame(f):
    t = f * DUR / 1000.0
    lh, rh, lean, look, talk, k_set = pose(t)
    img = BACK * LAMP * 0.9
    fig = Canvas(SS, 0.0); shirt = Canvas(SS, 0.0); dark = Canvas(SS, 0.0); skin = Canvas(SS, 0.0)
    hy = 13.5 + 2.2 * lean - 1.2 * (1 - look)                # head drops while polishing, leans in to talk
    sy = 24.0 + 1.6 * lean
    # torso: shoulders to counter, waistcoat with shirt showing at the V and sleeves
    fig.poly(spline([(CX - 15, sy + 1), (CX - 7, sy - 1.5), (CX + 7, sy - 1.5), (CX + 15, sy + 1),
                     (CX + 16, COUNTER + 2), (CX - 16, COUNTER + 2)], n=6), 1.0)
    shirt.poly([(CX - 4, sy - 1.5), (CX + 4, sy - 1.5), (CX, sy + 9)], 1.0)
    dark.poly([(CX - 1.2, sy + 0.5), (CX + 1.2, sy + 0.5), (CX + 0.8, sy + 5), (CX - 0.8, sy + 5)], 1.0)   # tie
    # neck and head
    capsule(skin, (CX, sy - 1), (CX, hy + 6), 2.8, 2.6, 1.0)
    head_pts = [(CX, hy - 8.5), (CX + 6.2, hy - 5), (CX + 6.6, hy + 1), (CX + 4.2, hy + 6.5), (CX, hy + 8.5),
                (CX - 4.2, hy + 6.5), (CX - 6.6, hy + 1), (CX - 6.2, hy - 5)]
    skin.poly(spline(head_pts, n=8), 1.0)
    # arms: shoulders -> elbows -> hands, sleeves (shirt) rolled to the elbow
    for side, hand in ((-1, lh), (1, rh)):
        sh = (CX + side * 12.5, sy + 1.5)
        el = ik2(sh[0], sh[1], hand[0], hand[1], 10.5, 10.5, bend=side)
        capsule(shirt, sh, el, 2.9, 2.3, 1.0)
        capsule(skin, el, hand, 2.0, 1.6, 1.0)
        skin.ellipse(hand[0], hand[1], 2.1, 1.9, 1.0)
    m_fig = np.clip(fig.raw() + shirt.raw() + skin.raw(), 0, 1)
    shade = lit(m_fig, light=(0.1, -0.9, 0.45), blur=1.6 * SS, base=1.0, amb=0.25)
    body = shade * 0.26
    body = np.where(shirt.raw() > 0.5, shade * 0.62, body)
    body = np.where(skin.raw() > 0.5, shade * 0.78, body)
    body = np.where(dark.raw() > 0.5, shade * 0.12, body)
    # face details: hair, brow shadow, eyes (glint when he looks up), moustache, mouth
    hair = (GY < hy - 3.2 + 1.2 * np.abs(GX - CX) / 6) & (skin.raw() > 0.5) & (GY < hy + 1)
    body = np.where(hair, shade * 0.12, body)
    for ex in (CX - 2.6, CX + 2.6):
        sock = np.exp(-(((GX - ex) / 1.8) ** 2 + ((GY - (hy + 0.3)) / 1.0) ** 2))
        body *= 1 - 0.75 * sock
        body = np.maximum(body, look * 0.7 * np.exp(-(((GX - ex) / 0.5) ** 2 + ((GY - (hy + 0.2)) / 0.5) ** 2)))
    tash = np.exp(-(((GX - CX) / 3.2) ** 4 + ((GY - (hy + 4.0)) / 0.8) ** 2))
    body = body * (1 - 0.8 * tash * (GY > hy + 3))
    mouth = np.exp(-(((GX - CX) / 1.8) ** 2 + ((GY - (hy + 5.6)) / (0.35 + 0.8 * talk)) ** 2))
    body = body * (1 - 0.85 * mouth)
    img = img * (1 - m_fig) + body * np.clip(LAMP, 0.5, 1.2)
    # the glass in his hands (or set down), with the cloth
    gc = Canvas(SS, 0.0)
    gxp, gyp = (lh[0] + 3 * (1 - k_set), lh[1] - 1)
    gc.poly([(gxp - 2.8, gyp - 7), (gxp + 2.8, gyp - 7), (gxp + 2.2, gyp + 1), (gxp - 2.2, gyp + 1)], 1.0)
    gm = gc.raw()
    glass = gm * (0.25 + 0.6 * smoothstep(gxp - 2.0, gxp - 1.2, GX) * (1 - smoothstep(gxp - 1.0, gxp - 0.2, GX)))
    img = np.maximum(img * (1 - 0.5 * gm), glass)
    if k_set < 0.5:
        cl = Canvas(SS, 0.0); cl.ellipse(rh[0], rh[1] + 1, 3.2, 2.4, 1.0)
        img = np.where(cl.raw() > 0.5, 0.55 * lit(cl.raw(), base=1.0), img)
    # the drink that slides across to you
    if 15.6 < t < 18.4:
        sx = CX + 12 + 95 * smoothstep(16.0, 17.6, t)
        dc = Canvas(SS, 0.0); dc.poly([(sx - 2.6, COUNTER - 6), (sx + 2.6, COUNTER - 6), (sx + 2.2, COUNTER), (sx - 2.2, COUNTER)], 1.0)
        liq = Canvas(SS, 0.0); liq.poly([(sx - 2.4, COUNTER - 3.6), (sx + 2.4, COUNTER - 3.6), (sx + 2.2, COUNTER), (sx - 2.2, COUNTER)], 1.0)
        img = np.where(dc.raw() > 0.5, 0.3, img); img = np.where(liq.raw() > 0.5, 0.55, img)
    # counter: dark wood with a lit front edge and grain
    ctr = (GY >= COUNTER)
    grain = 0.07 + 0.025 * np.sin(GX * 0.9 + 3 * np.sin(GY * 0.7))
    img = np.where(ctr, grain + 0.35 * np.exp(-((GY - COUNTER - 0.6) / 0.8) ** 2), img)
    out = downsample(np.clip(img, 0, 1), SS)
    # his words, as subtitles on the counter front
    if 8.6 < t < 19.2:
        fade = 1 - smoothstep(18.4, 19.2, t)
        n1 = int(np.clip((t - 8.6) * 7, 0, len(LINE1)))
        n2 = int(np.clip((t - 12.0) * 7, 0, len(LINE2)))
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, LINE1[:n1], CX - len(LINE1) * 3, 48.5, v=0.9 * fade)
        draw_text(tl, LINE2[:n2], CX - len(LINE2) * 3, 56.5, v=0.9 * fade)
        out = np.maximum(out * (1 - (tl > 0)), tl)
    return out


frames = [frame(f) for f in range(T)]
finish("20_bartender", frames, [DUR] * T)
