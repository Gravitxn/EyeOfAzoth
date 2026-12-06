"""#38 9 of Diamonds. It flips, and flips again. It's the joker..
One card, turning over in the dark. Nine of diamonds. Back. Nine of diamonds. Back...
and this time a grinning joker, who laughs, before it's quietly the nine again."""
import numpy as np
from scipy.ndimage import map_coordinates
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, spline

T, DUR = 196, 102
TS = 4                                         # texture resolution
CW, CH = 30.0, 44.0                            # card size (px)
CX, CY = 104.0, 32.0


def tex_base():
    c = Canvas(TS, 0.0)
    c.im = c.im.resize((int(CW * TS), int(CH * TS)))
    from PIL import ImageDraw
    c.d = ImageDraw.Draw(c.im)
    return c


def rounded(c, v):
    c.rect(1, 0, CW - 1, CH, v); c.rect(0, 1, CW, CH - 1, v)
    for x, y in ((1, 1), (CW - 1, 1), (1, CH - 1), (CW - 1, CH - 1)):
        c.ellipse(x, y, 1, 1, v)


def diamond(c, x, y, s, v):
    c.poly([(x, y - s), (x + s * 0.72, y), (x, y + s), (x - s * 0.72, y)], v)


def face_nine():
    c = tex_base(); rounded(c, 0.62)
    for x in (10.0, 20.0):
        for y in (11.0, 18.5, 25.5, 33.0):
            diamond(c, x, y, 3.0, 0.15)
    diamond(c, 15.0, 22.0, 3.0, 0.15)
    a = np.asarray(c.im, np.float32)
    small = np.zeros((int(CH), int(CW)), np.float32)
    draw_text(small, "9", 1.5, 1.5, v=1.0)
    small2 = np.rot90(small, 2)
    m = np.kron(np.maximum(small, small2), np.ones((TS, TS)))
    return np.where(m > 0, 0.12, a)


def face_back():
    c = tex_base(); rounded(c, 0.3)
    c.rect(2.5, 2.5, CW - 2.5, CH - 2.5, 0.16)
    a = np.asarray(c.im, np.float32)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]] / TS
    lattice = ((np.sin((xx + yy) * 1.6) > 0.6) | (np.sin((xx - yy) * 1.6) > 0.6)) & (a > 0.1) & (a < 0.2)
    return np.where(lattice, 0.32, a)


def face_joker(grin=1.0, laugh=0.0):
    c = tex_base(); rounded(c, 0.62)
    hx, hy = 15.0, 22.0 + laugh
    # jester's cap: three drooping points with bells
    for ang, bx, by in ((-1, 5.0, 11.0), (0, 15.0, 4.5), (1, 25.0, 11.0)):
        c.poly(spline([(hx - 6, hy - 6), (hx + ang * 4 - 2, hy - 11), (bx, by), (hx + ang * 4 + 2, hy - 11), (hx + 6, hy - 6)], n=4), 0.22)
        c.ellipse(bx, by, 1.6, 1.6, 0.5)
    c.ellipse(hx, hy, 7.5, 8.0, 0.55)
    c.ellipse(hx, hy, 7.0, 7.5, 0.7)
    for ex in (-3.0, 3.0):                         # narrowed, delighted eyes
        c.poly([(hx + ex - 2.2, hy - 1.5), (hx + ex + 2.2, hy - 2.6 - 0.5 * laugh), (hx + ex + 1.6, hy - 0.8), (hx + ex - 1.8, hy - 0.5)], 0.08)
    w = 4.2 + 1.6 * grin
    c.poly(spline([(hx - w, hy + 2), (hx, hy + 3.5 + 0.5 * laugh), (hx + w, hy + 2), (hx + w * 0.6, hy + 4.5 + 1.5 * grin + laugh),
                   (hx, hy + 6 + 2 * grin + laugh), (hx - w * 0.6, hy + 4.5 + 1.5 * grin + laugh)], n=5), 0.06)
    for k in range(-3, 4):                         # teeth
        c.rect(hx + k * 1.15 - 0.35, hy + 3.2, hx + k * 1.15 + 0.35, hy + 4.3, 0.75)
    a = np.asarray(c.im, np.float32)
    small = np.zeros((int(CH), int(CW)), np.float32)
    draw_text(small, "J", 1.5, 1.5, v=1.0)
    m = np.kron(np.maximum(small, np.rot90(small, 2)), np.ones((TS, TS)))
    return np.where(m > 0, 0.1, a)


NINE, BACK = face_nine(), face_back()
# flip schedule: (start, which face appears after this flip)
FLIPS = [(3.0, "back"), (4.0, "nine"), (5.6, "back"), (6.6, "joker"), (15.6, "back"), (16.6, "nine")]


def state(t):
    shown, ang = "nine", 0.0
    for t0, after in FLIPS:
        if t >= t0 + 0.6:
            shown = after
        elif t >= t0:
            u = smoothstep(t0, t0 + 0.6, t)
            ang = np.pi * u
            return (shown if u < 0.5 else after), ang
    return shown, ang


def frame(f):
    t = f * DUR / 1000.0
    which, ang = state(t)
    laugh = 0.0
    if which == "joker":
        laugh = (abs(np.sin(2 * np.pi * 3.2 * t)) * 1.2) * smoothstep(10.0, 10.3, t) * (1 - smoothstep(13.0, 13.4, t))
        tex = face_joker(grin=smoothstep(7.4, 9.0, t), laugh=laugh)
    else:
        tex = NINE if which == "nine" else BACK
    cth = np.cos(ang)
    hw = CW / 2 * max(abs(cth), 0.02)
    k = 0.12 * np.sin(ang)                         # perspective: one edge comes nearer as it turns
    float_y = 1.2 * np.sin(2 * np.pi * 0.25 * t) + laugh * 0.6 * np.sin(2 * np.pi * 9 * t)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    u = (x - (CX - hw)) / (2 * hw)
    hh = CH / 2 * (1 - k + 2 * k * u)
    v = (y - CY - float_y) / hh
    inside = (u >= 0) & (u <= 1) & (np.abs(v) <= 1)
    uu = u if cth >= 0 else u                      # the new face is already the right way round
    tx = np.clip(uu, 0, 1) * (CW * TS - 1)
    ty = (np.clip(v, -1, 1) + 1) / 2 * (CH * TS - 1)
    samp = map_coordinates(tex, [ty, tx], order=1)
    shade = 0.6 + 0.4 * abs(cth)
    out = np.where(inside, samp * shade, 0.0)
    # faint spotlight on the table behind
    out = np.maximum(out, 0.04 * np.exp(-(((x - CX) / 50) ** 2 + ((y - 60) / 6) ** 2)))
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("38_joker", frames, [DUR] * T)
