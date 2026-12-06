"""#25 Hey-ey-ey, get that cat outta here! C'mon Claude, it's all over the place!
A tidy "SYSTEM READY" screen. A cat trots in, bats the letters off one by one, does zoomies,
sits down for a wash, then bolts. The letters sheepishly fly back into place."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, lit, capsule, spline, FONT

T, DUR, SS = 196, 102, 3
GROUND = 58.0
TEXT = "SYSTEM READY"
TX0, TY0 = 104 - len(TEXT) * 3, 40
HOME = [(TX0 + i * 6, TY0) for i in range(len(TEXT))]


def cat_path(t):
    """x, facing, gait speed, pose ('walk','run','sit','groom'), body bob."""
    if t < 1.0:
        return None
    if t < 6.0:                              # trots in along the text line, swatting
        x = keyframes(t, [(1.0, -20), (6.0, 150)]); return x, 1, 1.4, "walk"
    if t < 8.2:                              # zoomies back the other way
        x = keyframes(t, [(6.0, 150), (6.4, 158), (8.2, 30)]); return x, (-1 if t > 6.4 else 1), 3.2, "run"
    if t < 9.0:
        x = keyframes(t, [(8.2, 30), (9.0, 104)]); return x, 1, 3.0, "run"
    if t < 14.0:
        return 104, 1, 0.0, ("sit" if t < 10.4 or t > 13.0 else "groom")
    x = keyframes(t, [(14.0, 104), (15.6, 240)]); return x, 1, 3.4, "run"


def draw_cat(c, x, facing, speed, mode, t):
    f = facing
    X = lambda dx: x + dx * f
    ph = 2 * np.pi * speed * t
    if mode in ("walk", "run"):
        stretch = 1.25 if mode == "run" else 1.0
        bob = abs(np.sin(ph)) * (2.0 if mode == "run" else 0.6)
        by = GROUND - 8 - bob
        c.ellipse(x, by, 9.5 * stretch, 4.3, 1.0)
        hx, hy = X(11 * stretch), by - 4.5
        # legs: diagonal pairs swing together
        for dx, p0 in ((6.5, 0.0), (-6.5, np.pi)):
            for k, off in enumerate((0.0, np.pi)):
                a = np.sin(ph + p0 + off) * (0.55 if mode == "run" else 0.4)
                sx = X(dx * stretch + (k - 0.5) * 2)
                fx = sx + np.sin(a) * 7 * f
                fy = GROUND - max(0, np.cos(ph + p0 + off)) * 2.5
                capsule(c, (sx, by + 1), (fx, fy), 2.0, 1.2, 1.0)
        tail = [(X(-9 * stretch), by - 1), (X(-14 * stretch), by - 6 - 2 * np.sin(ph * 0.5)), (X(-15 * stretch), by - 12)]
    else:                                    # sitting upright, front paws together
        by = GROUND - 9
        c.ellipse(x - 2 * f, by + 2, 7.5, 6.5, 1.0)                         # haunches
        c.poly([(X(-4), by + 3), (X(-3), by - 7), (X(4), by - 8), (X(6), by + 6)], 1.0)     # chest
        groom = (mode == "groom") * (0.5 + 0.5 * np.sin(2 * np.pi * 2.2 * t))
        hx, hy = X(3 + 1.5 * (mode == "groom")), by - 11 + 3 * (mode == "groom") + groom * 1.2
        paw_y = GROUND - 1 - (mode == "groom") * (9 + groom * 2)
        capsule(c, (X(3), by), (X(4 + 1.5 * (mode == "groom")), paw_y), 1.8, 1.4, 1.0)
        capsule(c, (X(1), by), (X(1.5), GROUND - 1), 1.8, 1.4, 1.0)
        tail = [(X(-8), GROUND - 1), (X(-14), GROUND - 1.5), (X(-17), GROUND - 4 - 1.5 * np.sin(2 * np.pi * 0.6 * t))]
    for p0, p1 in zip(spline(tail, closed=False, n=5), spline(tail, closed=False, n=5)[1:]):
        capsule(c, p0, p1, 1.4, 1.3, 1.0)
    c.ellipse(hx, hy, 4.4, 3.9, 1.0)
    for e in (-1, 1):                         # ears
        ex = hx + e * 2.0 + 0.8 * f
        c.poly([(ex - 1.6, hy - 2.6), (ex + 1.6, hy - 2.6), (ex + 0.4 * e, hy - 6.6)], 1.0)
    capsule(c, (hx, hy + 0.8), (hx + 3.6 * f, hy + 1.4), 2.2, 1.4, 1.0)    # muzzle
    return hx, hy


def letters():
    """Simulate every letter: knocked off when the cat's head passes, falling, bouncing; home again at the end."""
    r = np.random.default_rng(25)
    pos = [list(p) for p in HOME]; vel = [[0.0, 0.0] for _ in HOME]; ang = [0.0] * len(HOME); spin = [0.0] * len(HOME)
    hit = [False] * len(HOME)
    track = []
    dt = DUR / 1000.0
    for fi in range(T):
        t = fi * dt
        cp = cat_path(t)
        for i in range(len(HOME)):
            if not hit[i] and cp is not None and cp[3] == "walk" and abs(cp[0] + 10 - HOME[i][0]) < 2.5:
                if r.random() < 0.85 or i in (0, len(HOME) - 1):
                    hit[i] = True
                    vel[i] = [r.uniform(15, 45), r.uniform(-30, -8)]; spin[i] = r.uniform(-12, 12)
            if hit[i]:
                vel[i][1] += 120 * dt
                pos[i][0] += vel[i][0] * dt; pos[i][1] += vel[i][1] * dt; ang[i] += spin[i] * dt
                if pos[i][1] > GROUND - 7:
                    pos[i][1] = GROUND - 7; vel[i][1] *= -0.35; vel[i][0] *= 0.6; spin[i] *= 0.5
                if pos[i][0] > 180: pos[i][0] = 180; vel[i][0] *= -0.5
        track.append([(p[0], p[1], a, h) for p, a, h in zip(pos, ang, hit)])
    return track


TRACK = letters()


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    back = 1 - smoothstep(16.0, 19.2, t)                 # letters fly home at the end
    for i, (ch, (hx_, hy_)) in enumerate(zip(TEXT, HOME)):
        x, y, a, hit = TRACK[f][i]
        if not hit or back < 1:
            x = hx_ + (x - hx_) * back; y = hy_ + (y - hy_) * back; a *= back
        g = FONT.get(ch, FONT['?'])
        if abs(a) < 0.3:
            draw_text(img, ch, x, y, v=0.85)
        else:                                            # tumbled letter: rotate the glyph
            k = int(round(a / (np.pi / 2))) % 4
            gg = np.rot90(g, k)
            y0, x0 = int(y), int(x)
            if 0 <= y0 < H - gg.shape[0] and 0 <= x0 < W - gg.shape[1]:
                img[y0:y0 + gg.shape[0], x0:x0 + gg.shape[1]] = np.maximum(img[y0:y0 + gg.shape[0], x0:x0 + gg.shape[1]], gg * 0.85)
    img[int(GROUND) + 1:, :] = 0.05                      # the floor line
    img[int(GROUND) + 1, 20:188] = 0.2
    cp = cat_path(t)
    if cp is not None:
        x, facing, speed, mode = cp
        c = Canvas(SS, 0.0)
        hx, hy = draw_cat(c, x, facing, speed, mode, t)
        m = c.raw()
        v = lit(m, light=(0.4 * facing, -0.8, 0.5), blur=1.6 * SS, base=1.0, amb=0.25) * 0.75
        # stripes on the back, eyes
        gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / SS
        v = v * (1 - 0.35 * (np.sin(gx * 1.6) > 0.55) * (gy < GROUND - 9))
        blink = 11.6 < t < 11.8
        for e in (-1.3, 1.3):
            ex, ey = hx + (e + 1.4) * facing, hy - 0.3
            eye = np.exp(-(((gx - ex) / 0.7) ** 2 + ((gy - ey) / (0.15 if blink else 0.9)) ** 2))
            v = np.where(eye > 0.4, 0.95, v)
        mm = downsample(m, SS); vv = downsample(v, SS)
        img = img * (1 - mm) + vv
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("25_cat", frames, [DUR] * T)
