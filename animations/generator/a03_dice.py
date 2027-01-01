"""#3 A man sits at a table. He rolls two dice, taps his fingers in contemplation,
then collects the dice begrudgingly.
v2: profile head, tapered limbs, lamp-lit shading, anticipation/follow-through, a sigh."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, rot, keyframes, smoothstep, spline, lit, ik2

T, DUR, SS = 196, 102, 4
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS
TABLE_Y = 44.0
LAMP = (124.0, 7.0)
KEY = (0.75, -0.75, 0.45)          # lamp is up and to his right
fall = np.clip(0.35 + 1.0 * np.exp(-(((GX - LAMP[0]) / 70) ** 2 + ((GY - LAMP[1] - 25) / 55) ** 2)), 0, 1.2)
HIP = (49.0, 46.0)

PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
        6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}
DIE_END = [(100, 1), (110, 2)]


def capsule(c, p0, p1, r0, r1, v):
    (x0, y0), (x1, y1) = p0, p1
    a = np.arctan2(y1 - y0, x1 - x0)
    nx, ny = -np.sin(a), np.cos(a)
    pts = [(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)]
    c.poly(pts, v)
    c.ellipse(x0, y0, r0, r0, v)
    c.ellipse(x1, y1, r1, r1, v)


def die(c, cx, cy, ang, face, v=0.88):
    s = 3.3
    sq = rot([(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)], cx, cy, ang)
    c.poly(sq, v)
    for px, py in PIPS[face]:
        (x, y), = rot([(cx + px * 1.7, cy + py * 1.7)], cx, cy, ang)
        c.ellipse(x, y, 0.6, 0.6, 0.0)


def die_path(t, x0, y0, xs, seed):
    r = np.random.default_rng(seed)
    t_throw, t_land = 1.95, 3.9
    if t < t_throw:
        return None
    if t > t_land:
        return xs, TABLE_Y - 3.3, 0.0, None
    u = (t - t_throw) / (t_land - t_throw)
    x = x0 + (xs - x0) * (1 - (1 - u) ** 2.4)
    seg = [0.0, 0.38, 0.68, 0.88, 1.0]
    hts = [0, 8.0, 3.5, 1.0]
    y, fi = TABLE_Y - 3.3, 0
    for i in range(4):
        if seg[i] <= u <= seg[i + 1]:
            w = (u - seg[i]) / (seg[i + 1] - seg[i])
            y = (y0 + ((TABLE_Y - 3.3) - y0) * w ** 2 - 5 * np.sin(np.pi * w) * (1 - w)) if i == 0 else TABLE_Y - 3.3 - hts[i] * 4 * w * (1 - w)
            fi = i
    ang = (1 - u) ** 1.6 * (13 + 6 * r.random()) * (1 if seed % 2 else -1)
    faces = list(r.integers(1, 7, 4))
    return x, y, ang, int(faces[min(fi, 3)])


def pose(t):
    """All the timing lives here."""
    lean = keyframes(t, [(0, 0.10), (1.4, 0.10), (1.75, 0.02), (2.2, 0.20), (2.8, 0.14), (4.4, 0.18), (5.4, 0.08),
                         (13.8, 0.08), (15.8, 0.42), (17.4, 0.30), (18.8, 0.10), (20, 0.10)])
    sigh = keyframes(t, [(0, 0.0), (4.3, 0.0), (4.9, 1.0), (5.7, -0.6), (6.6, 0.0), (20, 0.0)])
    head = keyframes(t, [(0, 0.0), (2.0, 0.0), (2.6, 0.10), (4.0, 0.22), (6.5, 0.30), (9.0, 0.30), (9.8, 0.05),
                         (11.0, 0.05), (11.8, 0.25), (14.0, 0.25), (16.0, 0.15), (19.0, 0.0), (20, 0.0)])
    shake = np.sin(2 * np.pi * t * 4.6) * 1.4 * smoothstep(0.1, 0.4, t) * (t < 1.4)
    if t < 1.4:
        hand, mode = (72 + shake * 0.3, 32 + shake), "fist"
    elif t < 1.8:     # wind up
        hand, mode = keyframes(t, [(1.4, (72, 32)), (1.8, (66, 30))]), "fist"
    elif t < 2.05:    # throw
        hand, mode = keyframes(t, [(1.8, (66, 30)), (2.05, (88, 36))]), "fist" if t < 1.95 else "open"
    elif t < 2.6:     # follow-through
        hand, mode = keyframes(t, [(2.05, (88, 36)), (2.6, (90, 38))]), "open"
    elif t < 3.6:
        hand, mode = keyframes(t, [(2.6, (90, 38)), (3.6, (80, 41.6))]), "flat"
    elif t < 13.8:
        hand, mode = (80 + 0.4 * np.sin(2 * np.pi * t / 5), 41.6), "tap"
    elif t < 15.8:
        hand, mode = keyframes(t, [(13.8, (80, 41.6)), (15.8, (93, 41.4))]), "flat"
    elif t < 17.6:
        hand, mode = keyframes(t, [(15.8, (93, 41.4)), (17.6, (82, 41.4))]), "flat"
    elif t < 18.4:
        hand, mode = keyframes(t, [(17.6, (82, 41.4)), (18.4, (80, 40.0))]), "fist"
    else:
        hand, mode = keyframes(t, [(18.4, (80, 40)), (19.6, (72, 32)), (20, (72, 32))]), "fist"
    return lean, sigh, head, hand, mode


def body_points(lean, sigh):
    """Torso outline (facing right), rotated about the hip by `lean`."""
    P = [(41.5, 47), (40.6, 40), (39.4, 33), (41.0, 27.0 - sigh * 0.5), (44.6, 23.4 - sigh * 0.7), (49.0, 22.4 - sigh * 0.8),
         (52.6, 24.4 - sigh * 0.5), (55.0, 29.5 - sigh * 0.3), (54.2, 36), (53.6, 42), (54.0, 47.5)]
    return rot(P, HIP[0], HIP[1], lean)


def frame(f):
    t = f * DUR / 1000.0
    lean, sigh, headtilt, (hx, hy), mode = pose(t)
    img = np.zeros((H * SS, W * SS), np.float32)

    # chair (behind)
    ch = Canvas(SS, 0.0)
    ch.poly(spline([(31, 20), (34.5, 19), (35.5, 50), (32.5, 50)], n=3), 1.0)
    ch.rect(31, 46.5, 57, 49.5, 1.0)
    ch.rect(32.5, 49.5, 34.5, 64, 1.0)
    ch.rect(53, 49.5, 55, 64, 1.0)
    cm = ch.raw()
    img = img * (1 - cm) + lit(cm, KEY, blur=1.5 * SS, base=0.16, amb=0.3)

    # far arm resting on the thigh (darker, behind)
    shoulder = rot([(50.5, 26 - sigh * 0.7)], HIP[0], HIP[1], lean)[0]
    fa = Canvas(SS, 0.0)
    capsule(fa, rot([(48, 27)], HIP[0], HIP[1], lean)[0], (53, 39), 3.0, 2.3, 1.0)
    capsule(fa, (53, 39), (65, 43), 2.3, 1.8, 1.0)
    fam = fa.raw()
    img = img * (1 - fam) + lit(fam, KEY, blur=2 * SS, base=0.14, amb=0.3)

    # legs: thigh along the seat, shin down, shoe
    lg = Canvas(SS, 0.0)
    lg.poly(spline([(41, 42.5), (59, 41.8), (73, 42.3), (75.5, 46), (73, 49.2), (43, 49.5)], n=5), 1.0)
    capsule(lg, (72.5, 46), (73.5, 61.5), 3.0, 2.3, 1.0)
    lg.poly(spline([(70.5, 60), (76, 60), (81, 62), (81, 64), (70.5, 64)], n=3), 1.0)
    lgm = lg.raw()
    img = img * (1 - lgm) + lit(lgm, KEY, blur=2.5 * SS, base=0.24, amb=0.3)

    # torso
    bd = Canvas(SS, 0.0)
    bd.poly(spline(body_points(lean, sigh)), 1.0)
    bdm = bd.raw()
    img = img * (1 - bdm) + lit(bdm, KEY, blur=2.4 * SS, base=0.44, amb=0.22)
    for x0, y0, x1, y1 in ((43, 30, 50, 36), (42, 37, 50, 41), (44, 43, 53, 44.5)):           # creases in the shirt
        (ax, ay), (bx, by) = rot([(x0, y0), (x1, y1)], HIP[0], HIP[1], lean)
        cr = Canvas(SS, 0.0); cr.line([(ax, ay), ((ax + bx) / 2, (ay + by) / 2 + 1.0), (bx, by)], 1.0, 0.5)
        img = img * (1 - 0.30 * cr.raw() * bdm)

    # head (profile, facing right) on the neck
    neck_base = rot([(52.0, 24.5 - sigh * 0.6)], HIP[0], HIP[1], lean)[0]
    a = lean + headtilt
    hc = (neck_base[0] + 2.0 + 7.5 * np.sin(a), neck_base[1] - 8.5 * np.cos(a) + 1.5)
    HEAD = [(-5.4, -2.2), (-5.0, -6.2), (-2.2, -8.6), (1.8, -8.4), (4.4, -6.0), (5.0, -3.0), (5.3, -1.6),
            (7.0, 2.4), (5.6, 3.0), (5.9, 4.2), (5.3, 4.9), (5.6, 5.8), (4.7, 6.8), (3.8, 8.4), (1.0, 8.2),
            (-0.8, 6.0), (-2.0, 5.0), (-5.0, 3.0)]
    hp = rot([(hc[0] + x, hc[1] + y) for x, y in HEAD], hc[0], hc[1], headtilt * 0.9 + lean * 0.3)
    hd = Canvas(SS, 0.0)
    hd.poly(spline(hp), 1.0)
    # neck
    nk = rot([(hc[0] - 1.8, hc[1] + 4.5), (hc[0] + 2.6, hc[1] + 6.8)], hc[0], hc[1], headtilt * 0.9 + lean * 0.3)
    hd.poly(spline([nk[0], nk[1], (neck_base[0] + 3.0, neck_base[1] + 1.5), (neck_base[0] - 3.5, neck_base[1] + 0.5)], n=3), 1.0)
    hdm = hd.raw()
    skin = lit(hdm, KEY, blur=1.8 * SS, base=0.62, amb=0.22)
    # eye socket, ear, hair
    ang = headtilt * 0.9 + lean * 0.3
    def at(x, y):
        return rot([(hc[0] + x, hc[1] + y)], hc[0], hc[1], ang)[0]
    def g(p, rx, ry):
        return np.exp(-(((GX - p[0]) / rx) ** 2 + ((GY - p[1]) / ry) ** 2))
    skin *= 1 - 0.45 * g(at(3.6, -0.9), 1.3, 1.0)
    skin *= 1 - 0.25 * g(at(-1.2, 1.0), 1.2, 1.9)
    img = img * (1 - hdm) + skin
    hr = Canvas(SS, 0.0)
    hr.poly(spline([at(-5.8, 1.5), at(-5.8, -5.8), at(-2.6, -9.2), at(2.2, -9.0), at(4.8, -6.4), at(3.2, -5.8),
                    at(0.4, -6.4), at(-1.6, -4.0), at(-2.4, 0.0), at(-4.0, 2.8)]), 1.0)
    hrm = hr.raw()
    img = img * (1 - hrm) + lit(hrm, KEY, blur=1.5 * SS, base=0.12, amb=0.4)
    # eye: a dark glint pointing at the dice
    img = np.where(g(at(3.7, -0.8), 0.45, 0.4) > 0.5, 0.05, img)
    img = np.where(g(at(3.0, -2.6), 1.3, 0.28) > 0.5, img * 0.4, img)   # brow

    # table, glass
    tb = Canvas(SS, 0.0)
    tb.rect(62, TABLE_Y, 198, TABLE_Y + 1.6, 0.62)
    tb.rect(62, TABLE_Y + 1.6, 198, TABLE_Y + 3.8, 0.16)
    tb.rect(68, TABLE_Y + 3.8, 71, 64, 0.08)
    tb.rect(187, TABLE_Y + 3.8, 190, 64, 0.08)
    tbm = tb.raw()
    img = np.where(tbm > 0, tbm, img)
    gl = Canvas(SS, 0.0)
    gl.poly(spline([(168, TABLE_Y - 8), (175, TABLE_Y - 8), (174.4, TABLE_Y), (168.6, TABLE_Y)], n=3), 0.14)
    gl.rect(168.8, TABLE_Y - 4.5, 174.2, TABLE_Y - 0.3, 0.32)
    gl.line([(169.2, TABLE_Y - 7.5), (169.6, TABLE_Y - 1)], 0.6, 0.5)
    glm = gl.raw()
    img = np.where(glm > 0, glm, img)

    # dice
    dc = Canvas(SS, 0.0)
    dshadow = Canvas(SS, 0.0)
    for i, (xs, face_end) in enumerate(DIE_END):
        p = die_path(t, 89 + i * 2, 35 - i, xs, seed=11 + i)
        if p is None:
            continue
        x, y, angd, face = p
        if t > 15.8:
            x = min(xs, hx + 7 + i * 8)
            y = TABLE_Y - 3.3
            angd = 0.12 * np.sin(x * 0.9 + i)   # they rattle as they're dragged
            if t > 17.9:
                continue
        face = face if face is not None else face_end
        dshadow.ellipse(x + 0.6, TABLE_Y + 0.2, 3.6, 0.6, 1.0)
        die(dc, x, y, angd, face)
    img = img * (1 - 0.6 * dshadow.raw())
    dm = dc.raw()
    img = np.where(dm > 0, dm * (0.85 + 0.15 * (GY < TABLE_Y - 3.3)), img)
    img = np.where((dm == 0) & (dc.raw() == 0) & False, img, img)

    # near arm: shoulder -> elbow -> wrist with a hand that changes shape
    L1 = L2 = 16.5
    wrist = (hx - 3.0, hy + 0.3) if mode != "fist" else (hx - 2.6, hy + 0.4)
    dxw, dyw = wrist[0] - shoulder[0], wrist[1] - shoulder[1]
    dw = np.hypot(dxw, dyw)
    if dw > L1 + L2 - 0.3:
        k = (L1 + L2 - 0.3) / dw
        nwx, nwy = shoulder[0] + dxw * k, shoulder[1] + dyw * k
        hx, hy = hx + (nwx - wrist[0]), hy + (nwy - wrist[1])
        wrist = (nwx, nwy)
    ex, ey = ik2(shoulder[0], shoulder[1], wrist[0], wrist[1], L1, L2, bend=1)
    ar = Canvas(SS, 0.0)
    capsule(ar, shoulder, (ex, ey), 3.1, 2.3, 1.0)
    capsule(ar, (ex, ey), wrist, 2.3, 1.45, 1.0)
    arm = ar.raw()
    hand = Canvas(SS, 0.0)
    if mode == "fist":
        hand.poly(spline([(wrist[0], wrist[1] - 2.2), (hx + 1.6, hy - 2.6), (hx + 3.2, hy - 0.6), (hx + 2.6, hy + 2.2),
                          (hx - 0.4, hy + 2.6), (wrist[0], wrist[1] + 1.8)]), 1.0)
    else:
        lift_all = 0.0
        hand.poly(spline([(wrist[0], wrist[1] - 1.7), (hx + 1.2, hy - 1.6), (hx + 2.6, hy - 0.8), (hx + 2.2, hy + 1.2),
                          (wrist[0] + 0.5, wrist[1] + 1.5)]), 1.0)
        for k in range(4):
            lift = 0.0
            if mode == "tap":
                cyc = (t * 1.1) % 1.0
                ph = cyc - (3 - k) * 0.085        # pinky first, index last
                lift = 1.9 * np.sin(np.pi * ph / 0.13) if 0 <= ph < 0.13 else 0.0
                if (t % 3.7) > 2.9:
                    lift = 0.0
            if mode == "open":
                lift = 1.0
            kx = hx + 1.8 - k * 0.45
            mid = (kx + 2.3, hy + 0.3 - lift * 0.6)
            tip = (kx + 4.6, hy + 1.3 - lift)
            hand.line(spline([(kx, hy), mid, tip], closed=False, n=4), 1.0, 1.05 - k * 0.08)
        hand.line([(wrist[0] + 1.0, wrist[1] + 0.2), (hx + 0.6, hy + 1.8)], 1.0, 1.0)   # thumb
    hm = hand.raw()
    limb = np.clip(arm + hm, 0, 1)
    shade = lit(limb, KEY, blur=1.8 * SS, base=0.5, amb=0.28)
    # separate the arm from the body behind it with a soft dark outline
    from scipy.ndimage import binary_erosion
    edge = (limb > 0.5) & ~binary_erosion(limb > 0.5, iterations=SS)
    shade = np.where(edge, shade * 0.55, shade)
    img = img * (1 - limb) + shade

    img = img * fall
    # lamp, cord, glow + dusty cone
    lp = Canvas(SS, 0.0)
    lp.line([(LAMP[0], 0), (LAMP[0], LAMP[1] - 3)], 0.25, 0.5)
    lp.poly(spline([(LAMP[0] - 6.5, LAMP[1] + 1), (LAMP[0] - 3, LAMP[1] - 3.2), (LAMP[0] + 3, LAMP[1] - 3.2), (LAMP[0] + 6.5, LAMP[1] + 1)], n=3), 0.24)
    lpm = lp.raw()
    img = np.where(lpm > 0, lpm, img)
    flick = 0.93 + 0.07 * np.sin(2 * np.pi * 13 * f / T) * np.sin(2 * np.pi * 7 * f / T)
    img = np.maximum(img, np.exp(-(((GX - LAMP[0]) / 3.3) ** 2 + ((GY - LAMP[1] - 1.2) / 1.1) ** 2)) * flick)
    cone = np.clip(1 - np.abs(GX - LAMP[0]) / (6 + (GY - LAMP[1]) * 1.15), 0, 1) * (GY > LAMP[1] + 1) * (GY < TABLE_Y) * 0.045
    img = np.where(img < 0.04, img + cone, img)
    return np.clip(downsample(img, SS), 0, 1)


frames = [frame(f) for f in range(T)]
finish("03_dice", frames, [DUR] * T, dither=True)
