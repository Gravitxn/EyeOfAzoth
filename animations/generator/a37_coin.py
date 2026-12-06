"""#37 The coin spins on the table top. Please, for the love of god, be tails...
Spinning upright, slowing, leaning, then the rattling wobble as it settles (faster and faster).
It lands. Skull side up. HEADS."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep

T, DUR, SS = 196, 102, 4
R, THICK = 15.0, 1.6
BETA = 0.5                                         # camera looks down this much (radians)
BASE = 52.0
LIGHT = np.array([-0.5, 0.8, 0.4]); LIGHT /= np.linalg.norm(LIGHT)
VIEW = np.array([0.0, np.sin(BETA), np.cos(BETA)])


def proj(p, cx):
    X, Y, Z = p
    return (cx + X, BASE - Y * np.cos(BETA) + Z * np.sin(BETA))


def emblem(side):
    """Shapes in disc coordinates (-1..1): a skull for heads, moon and stars for tails."""
    th = np.linspace(0, 2 * np.pi, 20)
    if side > 0:
        skull = [(0.42 * np.cos(a), -0.1 + 0.38 * np.sin(a)) for a in th]
        jaw = [(-0.22, 0.2), (0.22, 0.2), (0.18, 0.42), (-0.18, 0.42)]
        eyes = [[(x0 + 0.1 * np.cos(a), -0.05 + 0.1 * np.sin(a)) for a in th] for x0 in (-0.16, 0.16)]
        return [(skull, 0.35), (jaw, 0.35)] + [(e, -0.5) for e in eyes]
    moon = [(0.5 * np.cos(a), 0.5 * np.sin(a)) for a in th]
    bite = [(0.2 + 0.45 * np.cos(a), -0.1 + 0.45 * np.sin(a)) for a in th]
    return [(moon, 0.35), (bite, 0.0)]


def coin_state(t):
    lam = smoothstep(8.6, 15.0, t) ** 1.4                      # 0 upright, 1 flat
    # spin angle: fast and steady, then the settling wobble speeds up as it falls
    rate = 1.25 - 0.45 * smoothstep(0, 9, t) + 7 * lam ** 3
    psi = 0.0
    dt = 0.01
    for tt in np.arange(0, t, dt):
        l2 = smoothstep(8.6, 15.0, tt) ** 1.4
        psi += 2 * np.pi * (1.25 - 0.45 * smoothstep(0, 9, tt) + 7 * l2 ** 3) * dt * (l2 < 0.999)
    return lam, psi


STATES = [coin_state(f * DUR / 1000.0) for f in range(T)]


def frame(f):
    t = f * DUR / 1000.0
    lam, psi = STATES[f]
    if t > 15.0:
        lam = 1.0
    a = lam * np.pi / 2
    n = np.array([np.cos(psi) * np.cos(a), np.sin(a), np.sin(psi) * np.cos(a)])
    up = np.array([0.0, 1.0, 0.0])
    u = np.cross(n, up); un = np.linalg.norm(u)
    u = u / un if un > 1e-4 else np.array([1.0, 0, 0])
    w = np.cross(n, u)
    drift = 6 * np.sin(2 * np.pi * 0.08 * t) * (1 - lam)
    centre = np.array([0.0, R * np.cos(a) + THICK / 2 * np.sin(a), 0.0])
    cx = 104 + drift
    img = np.zeros((H * SS, W * SS), np.float32)
    gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / SS
    img += 0.05 * np.exp(-(((gx - 104) / 60) ** 2 + ((gy - BASE) / 10) ** 2))          # lamp-lit table
    # shadow under the coin
    sh = np.exp(-(((gx - cx - 4) / (R * (0.3 + 0.7 * lam) + 2)) ** 2 + ((gy - BASE - 0.5) / (2 + 3 * lam)) ** 2))
    img *= 1 - 0.7 * sh
    face_side = 1 if np.dot(n, VIEW) > 0 else -1
    nv = n * face_side
    c = Canvas(SS, 0.0)
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    back = [proj(centre - nv * THICK / 2 + R * (u * np.cos(q) + w * np.sin(q)), cx) for q in th]
    front = [proj(centre + nv * THICK / 2 + R * (u * np.cos(q) + w * np.sin(q)), cx) for q in th]
    c.poly(back, 0.25)
    for i in range(48):                                         # the milled edge between the faces
        j = (i + 1) % 48
        c.poly([back[i], back[j], front[j], front[i]], 0.3 + 0.12 * (i % 2))
    shade = 0.35 + 0.5 * max(0.0, float(np.dot(nv, LIGHT)))
    c.poly(front, shade)
    c.line(front + [front[0]], shade * 0.7, 0.5)
    for shape, dv in emblem(face_side * (1 if np.dot(n, up) >= 0 or lam < 0.99 else -1)):
        pts = [proj(centre + nv * THICK / 2 + R * 0.85 * (u * x + w * y), cx) for x, y in shape]
        c.poly(pts, shade if dv == 0 else max(0.02, shade + dv * 0.6 if dv < 0 else shade * 0.75))
    m = c.raw()
    img = np.where(m > 0, m, img)
    # a glint that slides across the face as it turns
    out = downsample(np.clip(img, 0, 1), SS)
    if t > 15.6:
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, "HEADS.", 104 - 18, 4, v=0.85 * smoothstep(15.6, 16.4, t) * (1 - smoothstep(18.8, 19.5, t)))
        out = np.maximum(out, tl)
    return out * (1 - smoothstep(19.2, 19.95, t)) * (smoothstep(-0.1, 0.4, t) if t < 0.4 else 1)


frames = [frame(f) for f in range(T)]
finish("37_coin", frames, [DUR] * T)
