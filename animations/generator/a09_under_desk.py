"""#9 I daren't take my eyes off him. Goodness knows what he's hiding under the desk...
v2: curved outlines, lamp-lit 3D-style shading, breathing, natural blinks, a guilty glance."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, capsule

T, DUR, SS = 196, 102, 4
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS
CX, DESK = 104.0, 41.0
LAMP = (40.0, 17.0)
fall = np.clip(np.exp(-(((GX - LAMP[0]) / 85) ** 2 + ((GY - LAMP[1]) / 60) ** 2)) * 1.25, 0.35, 1.2)
KEY = (-0.85, -0.15, 0.55)     # light comes from the lamp on the left


def mask(draw):
    c = Canvas(SS, 0.0)
    draw(c)
    return c.raw()


def blinkf(t):
    for b in (3.1, 11.6, 11.95, 17.3):
        if b <= t < b + 0.22:
            return 0.12 + 0.88 * abs((t - b) / 0.11 - 1)
    return 1.0


def frame(f):
    t = f * DUR / 1000.0
    breath = 0.45 * np.sin(2 * np.pi * t / 4.1)
    sway = 0.35 * np.sin(2 * np.pi * t / 7.3) + 0.2 * np.sin(2 * np.pi * t / 2.9)
    tilt = keyframes(t, [(0, 0.0), (6, 0.0), (8, 0.9), (14, 0.9), (16, -0.3), (19, 0.0), (20, 0.0)])
    shift = keyframes(t, [(0, 0.0), (9.4, 0.0), (10.2, 2.6), (11.0, 1.0), (14.4, 1.0), (15.0, 3.6), (16.5, 0.0), (20, 0.0)])
    smile = keyframes(t, [(0, 0.0), (12.5, 0.0), (14.5, 1.0), (17.5, 1.0), (19, 0.0), (20, 0.0)])
    # eyes: fixed on you, except one quick glance down at 9.6 s and again at 14.9 s
    look = keyframes(t, [(0, (0.0, 0.0)), (9.5, (0.0, 0.0)), (9.65, (0.5, 0.9)), (10.1, (0.5, 0.9)), (10.3, (0.0, 0.0)),
                         (14.8, (0.0, 0.0)), (14.95, (0.6, 0.9)), (15.3, (0.6, 0.9)), (15.5, (0.0, 0.0)), (20, (0.0, 0.0))])
    bl = blinkf(t)

    hx, hy = CX + sway + tilt, 15.5 + breath * 0.5
    sh = 29 + breath                # shoulder line
    rdrop = shift * 0.35            # right shoulder follows the hidden hand

    img = np.zeros((H * SS, W * SS), np.float32)
    # back wall: lamp wash
    img += 0.0

    # --- jacket ---
    jm = mask(lambda c: c.poly(spline([(CX - 21, 66), (CX - 20.5, sh + 10), (CX - 21.5, sh + 3), (CX - 17, sh - .6), (CX - 7, sh - 3.2),
                                        (CX + 7, sh - 3.2), (CX + 17, sh - .6 + rdrop * 0.6), (CX + 21.5, sh + 3 + rdrop),
                                        (CX + 20.5, sh + 10 + rdrop), (CX + 21, 66)]), 1.0))
    jacket = lit(jm, KEY, blur=3 * SS, base=0.30, amb=0.3)
    img = img * (1 - jm) + jacket
    # shirt V, lapels, tie
    sm = mask(lambda c: c.poly(spline([(CX - 6.5, sh - 3), (CX, sh + 12), (CX + 6.5, sh - 3)], closed=True, n=4), 1.0))
    img = img * (1 - sm) + lit(sm, KEY, blur=2 * SS, base=0.7, amb=0.55)
    lm = mask(lambda c: (c.poly([(CX - 7, sh - 3), (CX - 1.5, sh + 11), (CX - 4.5, sh + 13), (CX - 11, sh - 1.5)], 1.0),
                         c.poly([(CX + 7, sh - 3), (CX + 1.5, sh + 11), (CX + 4.5, sh + 13), (CX + 11, sh - 1.5)], 1.0)))
    img = img * (1 - lm) + lit(lm, KEY, blur=1.5 * SS, base=0.36, amb=0.35)
    tm = mask(lambda c: (c.poly(spline([(CX - 1.4, sh - 1.6), (CX + 1.4, sh - 1.6), (CX + 0.9, sh + 0.6), (CX - 0.9, sh + 0.6)], n=3), 1.0),
                         c.poly([(CX - 0.9, sh + 0.4), (CX + 0.9, sh + 0.4), (CX + 2.0, sh + 11), (CX, sh + 13), (CX - 2.0, sh + 11)], 1.0)))
    img = img * (1 - tm) + lit(tm, KEY, blur=1.0 * SS, base=0.12, amb=0.4)

    # --- neck ---
    nm = mask(lambda c: c.poly(spline([(hx - 4.6, hy + 6), (hx + 4.6, hy + 6), (CX + 5.2, sh - 2.4), (CX, sh - 1.0), (CX - 5.2, sh - 2.4)], n=4), 1.0))
    neck = lit(nm, KEY, blur=2 * SS, base=0.46, amb=0.25)
    neck *= 0.75 + 0.25 * smoothstep(hy + 7, hy + 10, GY)   # under-chin shadow
    img = img * (1 - nm) + neck

    # --- head ---
    head_pts = [(0, -11.4), (5.4, -10.4), (7.9, -6.4), (8.4, -1.4), (7.9, 3.2), (6.6, 6.6), (4.2, 9.4), (1.6, 10.9),
                (-1.6, 10.9), (-4.2, 9.4), (-6.6, 6.6), (-7.9, 3.2), (-8.4, -1.4), (-7.9, -6.4), (-5.4, -10.4)]
    hm = mask(lambda c: (c.poly(spline([(hx + x, hy + y) for x, y in head_pts]), 1.0),
                         c.ellipse(hx - 8.4, hy + 0.2, 1.4, 2.7, 1.0), c.ellipse(hx + 8.4, hy + 0.2, 1.4, 2.7, 1.0)))
    face = lit(hm, KEY, blur=3.2 * SS, base=0.78, amb=0.2)
    # features shape the light
    def g(x, y, rx, ry):
        return np.exp(-(((GX - x) / rx) ** 2 + ((GY - y) / ry) ** 2))
    ex_off = 3.9
    for s in (-1, 1):
        face *= 1 - 0.38 * g(hx + s * ex_off, hy - 0.4, 2.8, 1.9)          # eye sockets
        face *= 1 - 0.25 * g(hx + s * 6.4, hy + 5.0, 1.8, 2.5) * (s > 0)    # cheek shadow on the dark side
    face += 0.16 * g(hx - 1.0, hy + 1.6, 0.6, 2.6) * hm                    # nose ridge catches the light
    face *= 1 - 0.45 * g(hx + 1.7, hy + 3.0, 1.0, 1.5)                     # nose shadow
    face *= 1 - 0.35 * g(hx, hy + 4.7, 1.6, 0.5)                           # under the nose
    face *= 1 - 0.25 * g(hx, hy + 8.5, 3.0, 0.9)                           # chin crease
    img = img * (1 - hm) + face * hm

    # hair (short, swept), darker and slightly lit
    hair_pts = [(-8.7, -1.8), (-9.0, -7), (-6.2, -11.6), (0, -13.0), (6.2, -11.8), (9.0, -7.2), (8.8, -2.2),
                (7.9, -5.6), (5.5, -8.6), (1, -8.4), (-3.5, -9.2), (-7.8, -5.8)]
    hrm = mask(lambda c: c.poly(spline([(hx + x, hy + y) for x, y in hair_pts]), 1.0))
    img = img * (1 - hrm) + lit(hrm, KEY, blur=2.5 * SS, base=0.18, amb=0.35)

    c = Canvas(SS, 0.0)
    feat = Canvas(SS, 0.0)
    # brows: low, level
    for s in (-1, 1):
        x0 = hx + s * 1.8
        x1 = hx + s * 6.6
        feat.line(spline([(x0, hy - 2.6), ((x0 + x1) / 2, hy - 3.25), (x1, hy - 2.9)], closed=False, n=4), 1.0, 1.1)
    fe = feat.raw()
    img = img * (1 - 0.8 * fe)
    # eyes
    eyes = Canvas(SS, 0.0)
    for s in (-1, 1):
        ex = hx + s * ex_off
        eyes.ellipse(ex, hy - 0.2, 2.1, 0.95 * bl, 1.0)
    em = eyes.raw()
    whites = em * (0.62 if True else 0)
    img = img * (1 - em) + whites * np.where(GX < hx, 1.0, 0.75)
    if bl > 0.6:
        for s in (-1, 1):
            ex = hx + s * ex_off + look[0] * 0.8
            ey = hy - 0.2 + look[1] * 0.5
            iris = g(ex, ey, 0.95, 0.95) > 0.5
            img = np.where(iris & (em > 0.5), 0.03, img)
            cl = g(ex - 0.35, ey - 0.35, 0.28, 0.28) > 0.5                 # catchlight from the lamp
            img = np.where(cl & (em > 0.5), 0.95, img)
    # eyelids
    lids = Canvas(SS, 0.0)
    for s in (-1, 1):
        ex = hx + s * ex_off
        lids.line(spline([(ex - 2.2, hy - 0.1), (ex, hy - 1.15 * bl - 0.05), (ex + 2.2, hy - 0.1)], closed=False, n=4), 1.0, 0.55)
    img = img * (1 - 0.85 * lids.raw())
    # mouth: a slow, slight smirk on one side
    mouth = Canvas(SS, 0.0)
    my = hy + 6.4
    mouth.line(spline([(hx - 3.0, my + 0.1), (hx - 1.0, my + 0.25), (hx + 1.2, my + 0.15 - smile * 0.15),
                       (hx + 3.0 + smile * 0.7, my - smile * 0.9)], closed=False, n=5), 1.0, 0.7)
    mm = mouth.raw()
    img = img * (1 - 0.75 * mm)
    img += 0.06 * g(hx, my + 1.4, 2.2, 0.5) * hm                               # lower lip highlight

    # --- arms and hands ---
    for side, el, wr in ((-1, (CX - 26.5, DESK - 3.2), (CX - 18, DESK - 1.4)), (1, (CX + 25.5 + shift * .4, DESK - 1.0 + rdrop), (CX + 22 + shift, DESK + 6))):
        shp = (CX + side * 19.0, sh + 3.2 + (rdrop if side > 0 else 0))
        img = img * (1 - .4 * np.exp(-((GX - CX - side * 17.5) / 1.3) ** 2) * (GY > sh + 6))                      # shadow between arm and body
        am = mask(lambda c: (capsule(c, shp, el, 4.1, 3.5, 1.0), capsule(c, el, wr, 3.4, 2.5, 1.0)))
        img = img * (1 - am) + lit(am, KEY, blur=2 * SS, base=0.34, amb=0.25)
    # shirt cuff + left hand resting on the desk, index finger lifts once (impatience)
    tap = 1.0 * max(0.0, np.sin(np.pi * (t - 6.2) / 0.35)) if 6.2 < t < 6.55 else 0.0
    hdm = mask(lambda c: (
        c.poly(spline([(CX - 24, DESK - 1.2), (CX - 19, DESK - 2.6), (CX - 12.5, DESK - 2.2), (CX - 8.2, DESK - 1.1),
                       (CX - 8.4, DESK + 0.3), (CX - 24, DESK + 0.4)]), 1.0),
        c.poly(spline([(CX - 9.4, DESK - 1.3 - tap), (CX - 6.2, DESK - 1.0 - tap), (CX - 6.0, DESK + 0.2), (CX - 9.6, DESK + 0.2)], n=3), 1.0)))
    hand = lit(hdm, KEY, blur=1.5 * SS, base=0.72, amb=0.25)
    for k in range(3):   # knuckle creases
        hand *= 1 - 0.18 * np.exp(-(((GX - (CX - 13 + k * 1.6)) / 0.35) ** 2 + ((GY - (DESK - 1.0)) / 0.9) ** 2))
    cuff = mask(lambda c: c.poly([(CX - 26, DESK - 1.5), (CX - 22.5, DESK - 2.2), (CX - 22, DESK + 0.5), (CX - 26, DESK + 0.5)], 1.0))
    img = img * (1 - hdm) + hand
    img = img * (1 - cuff) + cuff * 0.6

    # --- desk ---
    desk = Canvas(SS, 0.0)
    desk.rect(0, DESK, W, DESK + 1.2, 0.62)
    desk.rect(0, DESK + 1.2, W, DESK + 3.6, 0.2)
    dm = desk.raw() > 0
    img = np.where(dm, desk.raw(), img)
    under = GY > DESK + 3.6
    img = np.where(under, img * 0.12, img)
    legs = Canvas(SS, 0.0)
    legs.rect(9, DESK + 3.6, 14, 64, 0.08)
    legs.rect(193, DESK + 3.6, 198, 64, 0.08)
    img = np.maximum(img, legs.raw())
    # papers, pen, lamp
    obj = Canvas(SS, 0.0)
    obj.poly([(50, DESK + 0.2), (76, DESK + 0.2), (74, DESK - 0.7), (52, DESK - 0.7)], 0.7)
    obj.line([(CX - 3, DESK - 0.5), (CX + 8, DESK - 1.4)], 0.8, 0.6)
    obj.poly(spline([(LAMP[0] - 6, DESK), (LAMP[0] + 6, DESK), (LAMP[0] + 3, DESK - 2.2), (LAMP[0] - 3, DESK - 2.2)], n=3), 0.26)
    obj.line(spline([(LAMP[0], DESK - 2), (LAMP[0] - 4.5, LAMP[1] + 9), (LAMP[0] + 1.5, LAMP[1] + 2)], closed=False, n=5), 0.26, 0.9)
    obj.poly(spline([(LAMP[0] - 3, LAMP[1] - 1), (LAMP[0] + 6, LAMP[1] - 2.4), (LAMP[0] + 9.5, LAMP[1] + 4), (LAMP[0] + 1, LAMP[1] + 5)], n=3), 0.3)
    om = obj.raw()
    img = np.where(om > 0, om, img)
    img = img * fall
    # under the desk: the hidden hand, barely, and a glint
    hand_x = CX + 24 + shift
    img = np.where(under, np.maximum(img, 0.05 * g(hand_x, DESK + 9, 4.5, 2.4)), img)
    glint = 0.0
    if 10.1 < t < 10.6:
        glint = np.sin(np.pi * (t - 10.1) / 0.5)
    if 15.0 < t < 15.7:
        glint = np.sin(np.pi * (t - 15.0) / 0.7)
    if glint > 0:
        gxp, gyp = hand_x + 5, DESK + 9.5
        star = g(gxp, gyp, 0.45, 3.2) + g(gxp, gyp, 3.2, 0.45)
        img = np.where(under, np.maximum(img, np.clip(star, 0, 1) * glint), img)
    img = np.maximum(img, g(LAMP[0] + 4.5, LAMP[1] + 4.2, 3.8, 1.3) * 0.95)    # bulb
    return np.clip(downsample(img, SS), 0, 1)


frames = [frame(f) for f in range(T)]
finish("09_under_desk", frames, [DUR] * T, dither=True)
