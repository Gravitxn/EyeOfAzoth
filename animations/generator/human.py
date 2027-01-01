"""One human body, shared by every scene. Proportions are the usual figure-drawing ones: about
7.5 heads tall, hips just above halfway, fingertips at mid-thigh. Two views: side() and front().

Angles are in radians. For a limb, 0 hangs straight down and positive swings forward (side view)
or outward (front view). Everything is drawn on a Canvas as one silhouette; shade it with lit()."""
import numpy as np
from oled import capsule, spline


def _dir(a):
    return np.array([np.sin(a), np.cos(a)])                     # 0 = down, positive = towards +x


def leg_cycle(p):
    """(thigh angle, knee bend) for walking phase p: the knee folds as the leg swings through."""
    return 0.40 * np.sin(p) + 0.05, 0.10 + 0.72 * max(0.0, np.cos(p)) ** 1.6 + 0.12 * max(0.0, -np.cos(p))


def side(c, x, foot_y, h, phase=None, facing=1, lean=0.04, arms=None, nod=0.0, coat=False, v=1.0):
    """Side view, h px tall. phase=None stands still. arms: ((shoulder, elbow), (shoulder, elbow)) or None.
    Returns a dict of screen positions."""
    M = lambda q: (float(x + facing * q[0] * h), float(foot_y + (q[1] - low) * h))
    legs, low = [], 0.0
    for off in (0.0, np.pi):
        a, k = leg_cycle(phase + off) if phase is not None else ((0.07, 0.04) if off == 0 else (-0.07, 0.02))
        knee = _dir(a) * 0.245
        ankle = knee + _dir(a - k) * 0.235
        tilt = 0.0 if phase is None else 0.55 * max(0.0, -np.sin(phase + off)) * max(0.0, np.cos(phase + off)) * 1.6
        toe = ankle + np.array([np.cos(tilt) * 0.105, 0.022 + np.sin(tilt) * 0.10])
        legs.append((knee, ankle, toe)); low = max(low, ankle[1] + 0.03, toe[1] + 0.012)
    r = lambda k: k * h
    for knee, ankle, toe in legs:
        capsule(c, M((0, 0.0)), M(knee), r(.052), r(.036), v)
        capsule(c, M(knee), M(ankle), r(.036), r(.020), v)
        capsule(c, M(ankle + np.array([-.018, .012])), M(toe), r(.020), r(.013), v)
    up = np.array([np.sin(lean), -np.cos(lean)]); fw = np.array([np.cos(lean), np.sin(lean)])
    B = lambda f, u: M(fw * f + up * u)
    back = [(-.055, -.03), (-.062, .03), (-.040, .11), (-.058, .22), (-.045, .30)]
    front = [(.020, .325), (.062, .24), (.050, .14), (.048, .05), (.050, -.03)]
    c.poly(spline([B(*q) for q in back + front], n=6), v)
    if coat:
        s = 0.0 if phase is None else 0.02 * np.sin(phase * 2)
        c.poly(spline([B(-.060, .28), B(-.070, .05), M((-.095 - s, .24)), M((.075 + s, .24)), B(.062, .05), B(.066, .27)], n=6), v)
    sh = fw * -.004 + up * .285
    if arms is None:
        q = np.sin(phase) if phase is not None else 0.0
        arms = ((-.36 * q, .22 + .20 * max(0, -q)), (.36 * q, .22 + .20 * max(0, q)))
    hands = []
    for a, e in arms:
        el = sh + _dir(a + lean * 0) * .175; wr = el + _dir(a + e) * .145; hd = wr + _dir(a + e + .15) * .045
        capsule(c, M(sh), M(el), r(.034), r(.026), v); capsule(c, M(el), M(wr), r(.026), r(.017), v)
        capsule(c, M(wr), M(hd), r(.019), r(.013), v); hands.append(M(hd))
    neck = up * .325 + fw * .008
    skull = neck + up * .085 + fw * .018
    capsule(c, M(neck - up * .02), M(skull - up * .03), r(.030), r(.028), v)
    ca, sa = np.cos(nod), np.sin(nod)
    prof = [(-.052, -.005), (-.040, .045), (.004, .062), (.044, .042), (.052, .012), (.064, -.010), (.053, -.018),
            (.052, -.040), (.034, -.060), (.004, -.040), (-.030, -.038)]                     # brow, nose, chin, nape
    c.poly(spline([M(skull + fw * (a * ca + b * sa) + up * (b * ca - a * sa)) for a, b in prof], n=5), v)
    return dict(head=M(skull), hands=hands, hip=M((0, 0)), shoulder=M(sh))


def front(c, x, foot_y, h, phase=None, sway=1.0, arms=None, tilt=0.0, droop=0.0, coat=False, v=1.0):
    """Front (or back) view, h px tall, walking towards us if phase is given. arms: ((out, elbow, reach), same) for
    screen-left and screen-right; reach 0..1 foreshortens the forearm. droop: one shoulder lower. Returns positions."""
    s = np.sin(phase) if phase is not None else 0.0
    dx = 0.018 * s * sway
    M = lambda a, b: (float(x + a * h), float(foot_y + b * h))
    r = lambda k: k * h
    for side_ in (-1, 1):
        lift = max(0.0, side_ * (np.cos(phase) if phase is not None else 0.0))
        hx, kx, ax = side_ * .048 + dx, side_ * (.056 + .010 * lift) + dx * .6, side_ * .052
        ky, ay = -.27 - .035 * lift, -.035 - .060 * lift
        capsule(c, M(hx, -.50), M(kx, ky), r(.055), r(.037), v); capsule(c, M(kx, ky), M(ax, ay), r(.038), r(.022), v)
        c.poly([M(ax - .024, ay - .01), M(ax + .024, ay - .01), M(ax + side_ * .012 + .030, ay + .035), M(ax + side_ * .012 - .030, ay + .035)], v)
    sl, sr = -.795 + droop * .5, -.795 - droop * .5                       # shoulder heights
    d2 = -dx * .6
    c.poly(spline([M(-.085 + dx, -.47), M(-.078 + dx, -.56), M(-.066, -.64), M(-.090 + d2, -.73), M(-.112 + d2, sl + .012), M(-.085 + d2, sl - .018), M(-.036 + d2, -.845),
                   M(.036 + d2, -.845), M(.085 + d2, sr - .018), M(.112 + d2, sr + .012), M(.090 + d2, -.73), M(.066, -.64), M(.078 + dx, -.56), M(.085 + dx, -.47)], n=6), v)
    if coat:
        c.poly(spline([M(-.115 + d2, -.76), M(-.085, -.60), M(-.100 + dx, -.27), M(.100 + dx, -.27), M(.085, -.60), M(.115 + d2, -.76)], n=6), v)
    if arms is None:
        arms = ((.10, .02, .25 * max(0, s)), (.10, .02, .25 * max(0, -s)))
    hands = []
    for side_, y0, (a, e, reach) in zip((-1, 1), (sl, sr), arms):
        S = np.array([side_ * .118 + d2, y0 + .022])
        D = lambda q: np.array([side_ * np.sin(q), np.cos(q)])
        el = S + D(a) * .172; wr = el + D(a + e) * .150 * (1 - .6 * reach); hd = wr + D(a + e) * .048
        capsule(c, M(*S), M(*el), r(.034), r(.026), v); capsule(c, M(*el), M(*wr), r(.026 + .010 * reach), r(.018 + .012 * reach), v)
        capsule(c, M(*wr), M(*hd), r(.021 + .010 * reach), r(.014 + .008 * reach), v); hands.append(M(*hd))
    nx = d2 + .5 * tilt * .05
    capsule(c, M(d2, -.80), M(nx + tilt * .03, -.875), r(.034), r(.030), v)
    ct, st = np.cos(tilt), np.sin(tilt); hc = (nx + tilt * .06, -.932)
    head = [(0, -.068), (.036, -.056), (.050, -.018), (.046, .020), (.028, .054), (0, .066), (-.028, .054), (-.046, .020), (-.050, -.018), (-.036, -.056)]
    c.poly(spline([M(hc[0] + a * ct - b * st, hc[1] + a * st + b * ct) for a, b in head], n=5), v)
    return dict(head=M(*hc), hands=hands, scale=h)


# ---------- close-ups ----------

def face(GX, GY, ss, hx, hy, s=1.0, key=(-0.85, -0.15, 0.55), look=(0.0, 0.0), turn=0.0, open_=1.0, brow=0.0,
         talk=0.0, smile=0.0, moustache=False, base=0.80, hair=0.16):
    """A face from the front, lit from `key`. (hx, hy) is the middle of the head, which is about 22*s px tall.
    look: where the pupils point (-1..1). turn: how far the head is turned (-1..1). open_: eyelids. brow: + worried, - stern.
    talk: how open the mouth is (0..1). Returns (brightness, mask) at supersampled resolution."""
    from oled import Canvas, lit
    P = lambda pts: [(hx + x * s, hy + y * s) for x, y in pts]
    tx = turn * 1.7                                                   # features slide across as the head turns
    g = lambda x, y, rx, ry: np.exp(-(((GX - hx - x * s) / (rx * s)) ** 2 + ((GY - hy - y * s) / (ry * s)) ** 2))
    c = Canvas(ss, 0.0)
    c.poly(spline(P([(0, -11.2), (5.2, -10.2), (7.5, -6.4), (7.8, -1.6), (7.3, 3.0), (6.0, 6.9), (3.6, 9.9), (1.4, 11.0), (-1.4, 11.0),
                     (-3.6, 9.9), (-6.0, 6.9), (-7.3, 3.0), (-7.8, -1.6), (-7.5, -6.4), (-5.2, -10.2)])), 1.0)
    for k in (-1, 1):
        c.ellipse(hx + (k * 7.9 - turn * .8) * s, hy + 0.4 * s, 1.2 * s, 2.5 * s, 1.0)
    m = c.raw()
    v = lit(m, light=key, blur=3.0 * ss * s, base=base, amb=0.2)
    side = 1.0 if key[0] < 0 else -1.0                               # which side is in shadow
    for k in (-1, 1):
        v = v * (1 - 0.50 * g(k * 3.7 + tx, -0.7, 2.6, 1.7)) * (1 - 0.22 * g(k * 5.0 + tx * .6, 5.0, 1.5, 2.6))   # sockets, cheeks
        v = v * (1 + 0.22 * g(k * 4.6 + tx, 2.5, 1.8, 1.0))                                                     # cheekbones
    v = v * (1 + 0.28 * g(tx * 1.2 - side * .3, 1.6, 0.55, 2.6)) * (1 - 0.42 * g(tx * 1.2 + side * 1.6, 2.7, 0.9, 1.6))
    v = v * (1 - 0.45 * g(tx * 1.2, 4.3, 1.5, 0.45)) * (1 - 0.25 * g(tx, 8.6, 2.4, 0.7))                       # under nose, under lip
    d = Canvas(ss, 0.0); e = Canvas(ss, 0.0); lid = Canvas(ss, 0.0)
    for k in (-1, 1):
        x = k * 3.7 + tx
        d.line(spline(P([(x - k * 2.0, -2.7 - brow * .8), (x + k * .2, -3.5), (x + k * 2.4, -2.9 + brow * .5)]), closed=False, n=4), 1.0, 1.0 * s)
        e.ellipse(hx + x * s, hy - 0.3 * s, 1.85 * s, max(.12, .85 * open_) * s, 1.0)
        lid.line(spline(P([(x - 2.1, -0.1), (x, -0.3 - .95 * open_), (x + 2.1, -0.1)]), closed=False, n=4), 1.0, 0.5 * s)
    v = v * (1 - 0.82 * d.raw())
    em = e.raw() > 0.5
    v = np.where(em, 0.58 - 0.10 * (GX > hx) * side, v)
    for k in (-1, 1):
        x = k * 3.7 + tx + look[0] * .9
        v = np.where(em & (g(x, -0.3 + look[1] * .45, .85, .9) > .45), 0.03, v)
        v = np.where(em & (g(x - .35 * side, -0.62, .30, .30) > .45), 0.95, v)
    v = v * (1 - 0.8 * lid.raw())
    mo = Canvas(ss, 0.0)
    mo.poly(spline(P([(tx - 2.7 - smile * .5, 6.3 - smile * .6), (tx, 6.3 - talk * .25), (tx + 2.7 + smile * .5, 6.3 - smile * .6),
                      (tx, 6.9 + talk * 1.9)]), n=5), 1.0)
    v = v * (1 - 0.86 * mo.raw())
    if moustache:
        t = Canvas(ss, 0.0)
        t.poly(spline(P([(tx, 4.5), (tx + 2.2, 4.5), (tx + 4.3, 6.1), (tx + 4.9, 5.2), (tx + 3.9, 7.0), (tx + 1.5, 6.2), (tx, 5.9), (tx - 1.5, 6.2),
                         (tx - 3.9, 7.0), (tx - 4.9, 5.2), (tx - 4.3, 6.1), (tx - 2.2, 4.5)]), n=4), 1.0)
        v = v * (1 - t.raw()) + t.raw() * (.10 + .10 * lit(t.raw(), light=key, blur=ss * .8, base=1.0))
    h = Canvas(ss, 0.0)
    h.poly(spline(P([(-8.0, -1.6), (-8.5, -7.0), (-5.9, -11.4), (0, -12.8), (6.0, -11.6), (8.5, -7.0), (8.0, -1.8), (7.0, -5.4),
                     (4.6, -8.2), (.4, -8.4), (-3.4, -8.9), (-6.9, -5.6)])), 1.0)
    hm = h.raw()
    v = v * (1 - hm) + lit(hm, light=key, blur=2.0 * ss * s, base=hair * 1.6, amb=0.3) * (1 + .25 * np.sin(GX * 2.4 + GY * .8))
    return np.clip(v, 0, 1), np.clip(m + hm, 0, 1)


def grasping_hand(ss, px, py, s=1.0, clench=0.0, light=(-0.7, -0.5, 0.45)):
    """A big bony hand reaching in from the right, palm towards us. (px, py) is the middle of the palm; s=1 is about 26 px
    from wrist to fingertips. clench: 0 spread wide, 1 closing. Returns (brightness, mask)."""
    from oled import Canvas, lit
    Q = lambda x, y: (px + x * s, py + y * s)
    c = Canvas(ss, 0.0); crease = Canvas(ss, 0.0); nail = Canvas(ss, 0.0)
    c.poly(spline([Q(90, -3), Q(45, 0), Q(24, 1.8), Q(13, 2.6), Q(8.5, 3.4), Q(8.5, 8.6), Q(13, 9.0), Q(24, 11.2), Q(45, 14.0), Q(90, 19)], n=6), 1.0)   # forearm to wrist
    c.poly(spline([Q(9.5, 2.9), Q(5, -2.6), Q(0, -6.0), Q(-5.2, -5.6), Q(-6.6, -1.8), Q(-6.2, 2.6), Q(-3.8, 6.2), Q(1.5, 8.6), Q(9.5, 9.0)], n=7), 1.0)
    FING = [((-4.6, -4.9), 2.35, (5.6, 4.1, 3.2), 1.38), ((-6.2, -2.2), 2.80, (6.4, 4.7, 3.4), 1.45),
            ((-6.3, .9), 3.22, (6.0, 4.4, 3.3), 1.38), ((-4.9, 3.9), 3.66, (4.7, 3.4, 2.8), 1.18)]             # root, angle, bone lengths, width
    for (x, y), a, L, w in FING:
        p = np.array([x, y]); ang = a
        for j, l in enumerate(L):
            ang += (0.0, .16, .22)[j] * (1 if y < 0 else -1) * (.35 + clench * 2.2)
            q = p + np.array([np.cos(ang), -np.sin(ang)]) * l * (1 - .25 * clench * (j > 0))
            r0, r1 = w * (1 - .13 * j), w * (.84 - .13 * j)
            capsule(c, Q(*p), Q(*q), r0 * s, r1 * s, 1.0)
            c.ellipse(*Q(*q), r0 * .96 * s, r0 * .96 * s, 1.0) if j < 2 else None                                # knuckle
            n = np.array([np.sin(ang), np.cos(ang)])
            if j < 2:
                crease.line([Q(*(q - n * r0 * .7)), Q(*(q + n * r0 * .7))], 1.0, .35 * s)
            else:                                                                                          # a long dark nail
                d = np.array([np.cos(ang), -np.sin(ang)])
                nail.poly([Q(*(q - n * r1 * .8 - d * .6)), Q(*(q + n * r1 * .8 - d * .6)), Q(*(q + d * 2.6))], 1.0)
            p = q
    t0, t1, t2, t3 = np.array([3.4, 7.2]), np.array([-1.2, 11.4]), np.array([-5.4 - clench, 13.4 - 2 * clench]), np.array([-8.6, 13.6 - 3 * clench])
    for p, q, r0, r1 in ((t0, t1, 2.5, 1.9), (t1, t2, 1.8, 1.5), (t2, t3, 1.5, 1.0)):
        capsule(c, Q(*p), Q(*q), r0 * s, r1 * s, 1.0)
    crease.line(spline([Q(-5.4, 1.4), Q(-1.5, .6), Q(3.0, 3.4), Q(4.4, 7.2)], closed=False, n=5), 1.0, .45 * s)     # the lines of the palm
    crease.line(spline([Q(-5.2, -1.6), Q(-1.2, -1.8), Q(3.6, .2)], closed=False, n=5), 1.0, .4 * s)
    for y0, y1 in ((4.6, 4.2), (7.2, 8.0)):
        crease.line([Q(10, y0), Q(26, y1)], .7, .5 * s)                                                      # tendons
    m = np.clip(c.raw(), 0, 1)
    v = .55 * lit(m, light=light, blur=1.1 * ss * s, base=1.0, amb=0.10) + .45 * lit(m, light=light, blur=2.6 * ss * s, base=1.0, amb=0.10)
    v = v * (1 - .5 * crease.raw()) * (1 - .32 * np.exp(-((GXs(ss) - px - .5 * s) ** 2 + (GYs(ss) - py - 1.2 * s) ** 2) / (2 * (3.0 * s) ** 2)))
    nm = nail.raw()
    return np.clip(v * (1 - nm) + nm * .10, 0, 1), np.clip(m + nm, 0, 1)


def GXs(ss):
    from oled import W, H
    return (np.mgrid[0:H * ss, 0:W * ss][1].astype(np.float32) + .5) / ss


def GYs(ss):
    from oled import W, H
    return (np.mgrid[0:H * ss, 0:W * ss][0].astype(np.float32) + .5) / ss
