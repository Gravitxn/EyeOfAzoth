"""#16 Tarot cards. Perhaps she can give me the answer I crave.
Three cards dealt face down by candlelight and turned one by one: XVIII (the moon), XVI (the tower)...
and XIII. Her hand rests on the last. The candle gutters; the table clears; again.
Original card art."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, draw_text, text_width

T, DUR, SS = 196, 102, 3
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
CANDLE = (34.0, 30.0)
CW, CH = 15.0, 22.0                     # half sizes of a card
SLOTS = [76.0, 112.0, 148.0]
DEAL = [1.2, 2.2, 3.2]                  # when each card lands
FLIP = [5.0, 8.0, 11.5]                 # when each turns over
NUM = ["XVIII", "XVI", "XIII"]


def card_face(c, cx, cy, k, sx):
    """Draw face k, squashed horizontally by sx (for the flip)."""
    def P(x, y):
        return (cx + x * sx, cy + y)
    c.poly([P(-CW, -CH), P(CW, -CH), P(CW, CH), P(-CW, CH)], 0.78)
    c.poly([P(-CW + 1.5, -CH + 1.5), P(CW - 1.5, -CH + 1.5), P(CW - 1.5, CH - 1.5), P(-CW + 1.5, CH - 1.5)], 0.12)
    if k == 0:   # the moon over two towers, a path between
        c.ellipse(*P(0, -7), 6.0 * abs(sx), 6.0, 0.85)
        c.ellipse(*P(2.4, -8.2), 5.2 * abs(sx), 5.2, 0.12)
        c.poly([P(-11, 16), P(-11, 4), P(-8, 2), P(-5, 4), P(-5, 16)], 0.5)
        c.poly([P(5, 16), P(5, 4), P(8, 2), P(11, 4), P(11, 16)], 0.5)
        c.line([P(0, 18), P(-1.5, 12), P(1.5, 7)], 0.6, 0.8)
    elif k == 1:  # the tower struck: lightning, flame, falling stones
        c.poly([P(-5, 18), P(-4, -4), P(4, -4), P(5, 18)], 0.55)
        c.poly([P(-6, -4), P(0, -11), P(6, -4)], 0.7)
        c.line([P(9, -19), P(4, -13), P(7, -12), P(1, -6)], 0.95, 0.9)
        for x, y in ((-9, -2), (8, 4), (-10, 9)):
            c.rect(*P(x, y), *P(x + 1.6, y + 1.6), 0.6) if sx > 0 else None
    else:         # XIII: a skull and a scythe
        c.ellipse(*P(0, -2), 6.0 * abs(sx), 6.5, 0.85)
        c.poly([P(-3.5, 3), P(3.5, 3), P(3, 8), P(-3, 8)], 0.85)
        c.ellipse(*P(-2.3, -2), 1.6 * abs(sx), 1.8, 0.08)
        c.ellipse(*P(2.3, -2), 1.6 * abs(sx), 1.8, 0.08)
        c.poly([P(-0.6, 1.2), P(0.6, 1.2), P(0, 2.6)], 0.08)
        for i in range(-2, 3):
            c.line([P(i * 1.2, 5.5), P(i * 1.2, 7.6)], 0.08, 0.4)
        c.line([P(-11, 18), P(9, -16)], 0.6, 0.9)
        c.line([P(9, -16), P(1, -18), P(-6, -15)], 0.7, 0.9)


def card_back(c, cx, cy, sx):
    def P(x, y):
        return (cx + x * sx, cy + y)
    c.poly([P(-CW, -CH), P(CW, -CH), P(CW, CH), P(-CW, CH)], 0.5)
    c.poly([P(-CW + 1.5, -CH + 1.5), P(CW - 1.5, -CH + 1.5), P(CW - 1.5, CH - 1.5), P(-CW + 1.5, CH - 1.5)], 0.18)
    c.poly([P(0, -15), P(10, 0), P(0, 15), P(-10, 0)], 0.42)          # diamond
    c.poly([P(0, -11), P(6.5, 0), P(0, 11), P(-6.5, 0)], 0.18)
    c.ellipse(*P(0, 0), 2.4 * abs(sx), 2.4, 0.55)                     # an eye at the centre
    c.ellipse(*P(0, 0), 0.9 * abs(sx), 0.9, 0.08)


def frame(f):
    t = f * DUR / 1000.0
    flick = 0.85 + 0.1 * np.sin(2 * np.pi * 7 * f / T + 1) + 0.05 * np.sin(2 * np.pi * 23 * f / T)
    gutter = 1 - 0.85 * smoothstep(17.0, 18.4, t)        # candle dies down at the end
    relight = smoothstep(19.2, 19.9, t)
    glow = flick * max(gutter, relight)
    light = np.exp(-(((GX - CANDLE[0]) / 95) ** 2 + ((GY - CANDLE[1]) / 70) ** 2)) * glow
    cloth = 0.10 + 0.03 * (np.sin(GX * 2.2) * np.sin(GY * 2.2) > 0.2)
    img = cloth * (0.3 + 1.2 * light)

    # cards
    c = Canvas(SS, 0.0)
    clear = smoothstep(17.4, 18.6, t) if t < 19.0 else 1.0
    for k in range(3):
        if t < DEAL[k] - 0.6 or t > 18.6:
            continue
        land = smoothstep(DEAL[k] - 0.6, DEAL[k], t)
        cx = SLOTS[k] + (1 - land) * 40
        cy = 32 - (1 - land) * 40
        u = (t - FLIP[k]) / 0.6
        if u <= 0:
            card_back(c, cx, cy, 1.0)
        elif u >= 1:
            card_face(c, cx, cy, k, 1.0)
        else:
            sx = np.cos(np.pi * u)
            if sx > 0:
                card_back(c, cx, cy, max(0.05, sx))
            else:
                card_face(c, cx, cy, k, max(0.05, -sx))
    cards = c.raw()
    img = np.where(cards > 0, cards * (0.35 + 0.9 * light) * (1 - clear), img)

    # her hand: reaches in from the top right and rests a long nail on the last card
    reach = keyframes(t, [(0, 0.0), (12.4, 0.0), (13.6, 1.0), (16.4, 1.0), (17.2, 0.0), (20, 0.0)])
    if reach > 0.01:
        hx, hy = 162 + 40 * (1 - reach), 20 - 30 * (1 - reach)
        sl = Canvas(SS, 0.0)
        sl.poly(spline([(hx + 60, hy - 40), (hx + 14, hy - 9), (hx + 9, hy - 3), (hx + 15, hy + 3), (hx + 22, hy + 1), (hx + 70, hy - 26)]), 1.0)
        slm = sl.raw()
        img = np.where(slm > 0.5, lit(slm, (-0.8, 0.2, 0.55), blur=2 * SS, base=0.09, amb=0.4), img)
        h = Canvas(SS, 0.0)
        h.ellipse(hx + 7, hy - 1, 4.6, 3.4, 1.0)
        h.line(spline([(hx + 5, hy - 2), (hx + 1.5, hy - 1), (hx - 2, hy + 0.5)], closed=False, n=3), 1.0, 1.4)
        h.line(spline([(hx + 5, hy + 0.5), (hx + 2.5, hy + 3), (hx + 1.5, hy + 5.5)], closed=False, n=3), 1.0, 1.3)
        h.line(spline([(hx + 7, hy + 1.5), (hx + 5.5, hy + 4.5), (hx + 5, hy + 7)], closed=False, n=3), 1.0, 1.2)
        h.line(spline([(hx + 9, hy + 1.5), (hx + 8.5, hy + 4.5), (hx + 8.6, hy + 6.5)], closed=False, n=3), 1.0, 1.1)
        h.line([(hx + 4, hy - 3.6), (hx + 1, hy - 4.6)], 1.0, 1.2)
        hm = h.raw()
        skin = lit(hm, (-0.8, 0.2, 0.55), blur=1.2 * SS, base=0.8, amb=0.35) * (0.85 + 0.4 * light)
        img = np.where(hm > 0.5, skin, img)
        for nx_, ny_ in [(-2.2, 0.6), (1.4, 5.8), (5, 7.3), (8.6, 6.8)]:
            img = np.where((GX - (hx + nx_)) ** 2 + (GY - (hy + ny_)) ** 2 < 0.8, 0.04, img)
        img = np.where((GX - (hx + 5.6)) ** 2 + (GY - (hy + 2.2)) ** 2 < 1.0, 0.95, img)
        for k in range(6):
            px_, py_ = hx + 11 + k * 1.6, hy - 4 + k * 1.3
            img = np.where((GX - px_) ** 2 + (GY - py_) ** 2 < 0.5, 0.6, img)

    # candle
    cc = Canvas(SS, 0.0)
    cc.rect(CANDLE[0] - 3, CANDLE[1] + 4, CANDLE[0] + 3, CANDLE[1] + 22, 0.55)
    cc.rect(CANDLE[0] - 3, CANDLE[1] + 4, CANDLE[0] - 1.8, CANDLE[1] + 22, 0.75)
    cc.line([(CANDLE[0] + 2.4, CANDLE[1] + 5), (CANDLE[0] + 2.6, CANDLE[1] + 10)], 0.8, 0.8)
    cm2 = cc.raw()
    img = np.where(cm2 > 0, cm2 * (0.5 + 0.6 * glow), img)
    sway = 0.6 * np.sin(2 * np.pi * 9 * f / T)
    flame = np.exp(-(((GX - CANDLE[0] - sway * (CANDLE[1] + 3 - GY) / 6) / 1.3) ** 2 + ((GY - CANDLE[1]) / 3.2) ** 2))
    img = np.maximum(img, flame * glow * 1.1)
    out = downsample(np.clip(img, 0, 1), SS)
    for k in range(3):
        if FLIP[k] + 0.6 < t < 17.4:
            a = smoothstep(FLIP[k] + 0.6, FLIP[k] + 1.2, t)
            draw_text(out, NUM[k], SLOTS[k] - text_width(NUM[k]) / 2, 56, v=0.75 * a * (1 - clear))
    return out


frames = [frame(f) for f in range(T)]
finish("16_tarot", frames, [DUR] * T, dither=True)
