"""#20 A bartender offers a word of advice...
Polishing a glass under a low lamp. He sets it down, looks up, and leans in:
"TAKE THE LONG WAY / HOME TONIGHT." Then he slides a drink across and goes back to polishing."""
import numpy as np
import human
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
    # left hand holds the glass, right hand works the cloth round the rim
    polish = 2 * np.pi * 1.1 * t
    k_set = smoothstep(6.6, 7.6, t) * (1 - smoothstep(17.6, 18.8, t))
    lean = keyframes(t, [(0, 0.0), (7.6, 0.0), (8.4, 1.0), (16.0, 1.0), (16.6, 0.4), (18.6, 0.0), (20, 0.0)])
    look = keyframes(t, [(0, 0.0), (7.4, 0.0), (8.0, 1.0), (16.2, 1.0), (17.8, 0.0), (20, 0.0)])
    slide = smoothstep(15.6, 16.4, t) * (1 - smoothstep(17.0, 17.6, t))
    mix = lambda p, q: (p[0] * (1 - k_set) + q[0] * k_set, p[1] * (1 - k_set) + q[1] * k_set)
    lh = mix((CX - 4.5, 39.5), (CX - 17, COUNTER - 1.2))
    rh = mix((CX + 4.0 + 1.6 * np.cos(polish), 34.8 + 0.9 * np.sin(polish)), (CX + 17 + 13 * slide, COUNTER - 1.2))
    talk = abs(np.sin(2 * np.pi * 3.1 * t)) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.9 * t)) if 8.6 < t < 15.0 else 0.0
    return lh, rh, lean, look, talk, k_set


KEY = (-0.45, -0.75, 0.45)                                    # the lamp hangs a little to his right


def part(img, draw, base, blur=2.0, amb=0.25):
    """Paint one lit shape over the picture."""
    c = Canvas(SS, 0.0); draw(c); m = c.raw()
    return img * (1 - m) + lit(m, light=KEY, blur=blur * SS, base=base, amb=amb)


def frame(f):
    t = f * DUR / 1000.0
    lh, rh, lean, look, talk, k_set = pose(t)
    breath = 0.35 * np.sin(2 * np.pi * t / 4.0)
    img = BACK * LAMP * 0.75
    sy = 27.6 + 1.2 * lean - breath
    hx, hy = CX + 0.5 * np.sin(2 * np.pi * t / 6.7), 13.6 + 1.4 * lean + 1.0 * (1 - look) - breath * .6
    # shirt: square shoulders; then waistcoat, collar, bow tie
    img = part(img, lambda c: c.poly(spline([(CX - 20, 50), (CX - 19.5, sy + 5), (CX - 15.5, sy + .6), (CX - 7, sy - 1.9), (CX + 7, sy - 1.9),
                                              (CX + 15.5, sy + .6), (CX + 19.5, sy + 5), (CX + 20, 50)], n=6), 1.0), 0.62, blur=2.6)
    img = part(img, lambda c: (c.poly(spline([(CX - 12.5, sy - .3), (CX - 9, sy - 1.3), (CX - 4, sy + 7), (CX, sy + 12.5), (CX, 50), (CX - 15, 50), (CX - 14.5, sy + 8)], n=5), 1.0),
                               c.poly(spline([(CX + 12.5, sy - .3), (CX + 9, sy - 1.3), (CX + 4, sy + 7), (CX, sy + 12.5), (CX, 50), (CX + 15, 50), (CX + 14.5, sy + 8)], n=5), 1.0)), 0.22)
    for k in range(2):
        img = part(img, lambda c: c.ellipse(CX + .2, sy + 14.5 + k * 3, .6, .6, 1.0), 0.6, blur=.5)
    img = part(img, lambda c: c.poly([(hx - 3.6, hy + 6), (hx + 3.6, hy + 6), (CX + 4.2, sy + .2), (CX - 4.2, sy + .2)], 1.0), 0.48)        # neck
    img = img * (1 - .45 * np.exp(-(((GX - hx) / 5) ** 2 + ((GY - hy - 11.3) / 1.6) ** 2)) * (GY < sy))
    img = part(img, lambda c: (c.poly([(CX - 4.6, sy - 2.2), (CX - .3, sy + 1.6), (CX - 3.6, sy + 3.0), (CX - 6.0, sy - .8)], 1.0),
                               c.poly([(CX + 4.6, sy - 2.2), (CX + .3, sy + 1.6), (CX + 3.6, sy + 3.0), (CX + 6.0, sy - .8)], 1.0)), 0.85, blur=.8, amb=.5)
    img = part(img, lambda c: (c.poly([(CX, sy + 1.8), (CX - 3.3, sy + .3), (CX - 3.3, sy + 3.5)], 1.0), c.poly([(CX, sy + 1.8), (CX + 3.3, sy + .3), (CX + 3.3, sy + 3.5)], 1.0),
                               c.ellipse(CX, sy + 1.9, .8, .9, 1.0)), 0.14, blur=.8)
    blink = any(abs(t - b) < .09 for b in (2.3, 5.2, 9.9, 13.1, 16.9))
    fv, fm = human.face(GX, GY, SS, hx, hy, s=.92, key=KEY, look=(0.0, 1.0 - look), open_=.12 if blink else .45 + .5 * look,
                        brow=.5 * look * (t < 15.5) - .1, talk=talk, smile=smoothstep(15.0, 15.6, t) * (1 - smoothstep(17.6, 18.2, t)), moustache=True)
    img = img * (1 - fm) + fv * fm
    # arms: sleeves rolled to the elbow, bare forearms, hands that hold things
    for side, hand in ((-1, lh), (1, rh)):
        sh = (CX + side * 16.3, sy + 3.6)
        el = ((CX + side * 20.5) * (1 - k_set) + (CX + side * 23.5) * k_set, 42.5 * (1 - k_set) + 38.5 * k_set)
        img = img * (1 - .35 * np.exp(-(((GX - CX - side * 14.2) / 1.2) ** 2)) * (GY > sy + 6) * (GY < COUNTER))                            # arm's shadow on the body
        img = part(img, lambda c: capsule(c, el, hand, 2.5, 1.55, 1.0), 0.68, blur=1.2)
        img = part(img, lambda c: (capsule(c, sh, el, 3.5, 3.0, 1.0), capsule(c, el, (el[0] + (hand[0] - el[0]) * .22, el[1] + (hand[1] - el[1]) * .22), 3.0, 2.9, 1.0)), 0.66, blur=1.6)
    # the glass in his hand (or set down), then the fingers that hold it
    gxp, gyp = (CX - 1.0) * (1 - k_set) + (CX - 9.0) * k_set, 41.0 * (1 - k_set) + (COUNTER - .6) * k_set
    gc = Canvas(SS, 0.0); gc.poly([(gxp - 2.9, gyp - 7.5), (gxp + 2.9, gyp - 7.5), (gxp + 2.3, gyp), (gxp - 2.3, gyp)], 1.0)
    gm = gc.raw()
    shine = smoothstep(gxp - 2.0, gxp - 1.3, GX) * (1 - smoothstep(gxp - 1.0, gxp - 0.3, GX))
    img = np.where(gm > .5, img * .55 + .13 + .55 * shine + .30 * (GY < gyp - 6.9), img)
    hold = 1 - k_set
    if hold > .5:
        cl = lambda c: c.poly(spline([(rh[0] - 3.8, rh[1] - 1.0), (rh[0] + 1, rh[1] - 2.2), (rh[0] + 4.2, rh[1] + .4), (rh[0] + 3.4, rh[1] + 5.5), (rh[0] + .6, rh[1] + 3.4), (rh[0] - 1.8, rh[1] + 4.8)], n=5), 1.0)
        img = part(img, cl, 0.80, blur=1.0, amb=.35)
        for i in range(4):                                     # fingers round the glass, seen from the front
            img = part(img, lambda c: capsule(c, (lh[0] - .6, lh[1] - 3.4 + i * 1.45), (gxp + 1.6 - .25 * i, gyp - 5.0 + i * 1.45), .72, .62, 1.0), 0.80, blur=.5)
        for i in range(3):
            img = part(img, lambda c: capsule(c, (rh[0] + 2.6, rh[1] - 1.3 + i * 1.3), (rh[0] - .8 + .3 * i, rh[1] - 1.5 + i * 1.3), .68, .6, 1.0), 0.78, blur=.5)
    else:
        for side, hd in ((-1, lh), (1, rh)):                   # flat on the bar, fingers a little spread
            img = part(img, lambda c: c.ellipse(hd[0], hd[1] - .3, 2.5, 1.5, 1.0), 0.72, blur=.8)
            for i in range(4):
                img = part(img, lambda c: capsule(c, (hd[0] - side * (1.2 - .9 * i), hd[1] + .1), (hd[0] - side * (3.4 - 1.5 * i), hd[1] + 1.5), .62, .5, 1.0), 0.80, blur=.5)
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
