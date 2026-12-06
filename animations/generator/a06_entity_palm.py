"""#6 An ancient entity holds its hand up. Shapes carved in its palm, weeping blood.
It should never have escaped."""
import numpy as np
from PIL import Image, ImageDraw
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, lit

T, DUR, SS = 196, 102, 3
rng = np.random.default_rng(13)
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = gx / SS, gy / SS

PCX, PCY = 84.0, 40.0   # palm centre (resting)
K = 1.6

# sigils: polylines relative to the palm centre, drawn in order
def circ(cx, cy, r, n=24, a0=0.0, a1=2 * np.pi):
    return [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.linspace(a0, a1, n)]

SIGILS = [
    circ(0, 1, 7.5),
    [(0, -6.5), (0, 8.5)],
    [(-6.5, 1), (6.5, 1)],
    [(-4, -3), (4, 5)],
    [(-3, 5.5), (0, -2), (3, 5.5), (-3, 5.5)],          # small triangle
    circ(0, 1, 2.0),
    [(-9, -6), (-7.5, -9), (-6, -6)],                    # marks above
    [(6, -6), (7.5, -9), (9, -6)],
]
seg_len = []
for s in SIGILS:
    seg_len.append(sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(s, s[1:])))
TOTAL = sum(seg_len)
DRIPS = [(-7.3, 3.0, 9.5), (0.0, 8.5, 12.5), (6.8, 4.5, 7.0), (-3.0, 5.5, 5.5), (4.0, 5.0, 10.5)]   # x, y, final length


def draw_hand(c, ox, oy, curl, twitch):
    v = 0.3
    class Sc:
        def __init__(s, c): s.c = c
        def P(s, p): return (ox + (p[0] - ox) * K, oy + (p[1] - oy) * K)
        def poly(s, pts, val): s.c.poly([s.P(p) for p in pts], val)
        def line(s, pts, val, w): s.c.line([s.P(p) for p in pts], val, w * K)
        def ellipse(s, x, y, rx, ry, val):
            x2, y2 = s.P((x, y)); s.c.ellipse(x2, y2, rx * K, ry * K, val)
    c = Sc(c)
    # forearm from below right
    c.poly([(ox - 12, oy + 10), (ox + 12, oy + 10), (ox + 18, oy + 40), (ox - 6, oy + 40)], 0.2)
    # palm
    c.poly([(ox - 13, oy - 9), (ox + 12, oy - 10), (ox + 14, oy + 6), (ox + 9, oy + 13),
            (ox - 9, oy + 13), (ox - 14, oy + 5)], v)
    # fingers: long, knuckled
    fingers = [(-10.5, -9, 15, -0.10), (-4, -11, 19, -0.03), (2.5, -11, 20, 0.02), (8.5, -10, 16, 0.09)]
    for i, (fx, fy, L, ang) in enumerate(fingers):
        a = ang + twitch * (0.04 if i % 2 else -0.03)
        bend = curl * (0.10 + 0.04 * i)
        x0, y0 = ox + fx, oy + fy
        pts = [(x0, y0)]
        seglen = L / 3
        th = -np.pi / 2 + a
        for k in range(3):
            th += bend
            x1, y1 = pts[-1][0] + seglen * np.cos(th), pts[-1][1] + seglen * np.sin(th)
            pts.append((x1, y1))
        for k in range(3):
            w = 4.2 - k * 0.9
            c.line([pts[k], pts[k + 1]], v - 0.02 * k, w)
            c.ellipse(pts[k + 1][0], pts[k + 1][1], w * 0.55, w * 0.55, v + 0.05)   # knuckle
        c.ellipse(pts[-1][0], pts[-1][1] - 0.5, 1.2, 1.6, 0.42)  # long nail
    # thumb
    c.line([(ox - 12, oy + 4), (ox - 20, oy - 2), (ox - 23, oy - 9)], v, 4.0)
    c.ellipse(ox - 23, oy - 10, 1.3, 1.7, 0.42)


frames = []
for f in range(T):
    t = f * DUR / 1000.0
    rise = keyframes(t, [(0, 60.0), (0.4, 60.0), (3.6, 0.0), (16.8, 0.0), (19.6, 60.0), (20, 60.0)])
    ox, oy = PCX, PCY + rise
    curl = 0.08 + 0.05 * np.sin(2 * np.pi * t / 6.5)
    twitch = np.sin(2 * np.pi * t * 0.7) * (t > 11)

    # the entity: only its eyes, far apart, high up
    img = np.zeros((H * SS, W * SS), np.float32)
    ex, ey = 158, 16 + rise * 0.15
    open_ = smoothstep(8.8, 9.8, t) * (1 - smoothstep(16.6, 17.6, t))
    if 13.0 < t < 13.25:
        open_ *= 0.1
    for exo in (-11, 11):
        e = np.exp(-(((GX - (ex + exo)) / 3.6) ** 2 + ((GY - ey) / (0.25 + 1.3 * open_)) ** 2))
        img = np.maximum(img, e * 0.95 * open_)
        # the faintest brow above each eye
        brow = np.exp(-(((GX - (ex + exo)) / 6) ** 2 + ((GY - (ey - 4 + 0.08 * (GX - ex - exo) * np.sign(exo))) / 0.7) ** 2))
        img = np.maximum(img, brow * 0.12 * open_)

    c = Canvas(SS, 0.0)
    draw_hand(c, ox, oy, curl, twitch)
    hand = c.raw()
    hmask = hand > 0.01
    # skin: creases + light from below-left
    crease = 0.04 * np.sin(GY * 2.3 + np.sin(GX * 0.5) * 1.5) * np.sin(GX * 0.9)
    shade = np.clip(0.55 + 0.6 * ((GY - oy) / 30) - 0.3 * ((GX - ox) / 30), 0.25, 1.2)
    # rounded, fleshy lighting from below-left (the glow of what's under it)
    form = lit(hmask.astype(np.float32), (-0.45, 0.75, 0.5), blur=2.2 * SS, base=1.0, amb=0.3)
    hand = (hand * (0.45 + 0.75 * form) + crease) * shade
    img = np.where(hmask, hand, img)

    # carving: lines appear 4 s -> 10 s
    prog = smoothstep(4.0, 10.0, t) * TOTAL
    s = Image.new("F", (W * SS, H * SS), 0.0)
    d = ImageDraw.Draw(s)
    budget = prog
    for pts, L in zip(SIGILS, seg_len):
        if budget <= 0:
            break
        use = min(L, budget)
        acc, out = 0.0, [pts[0]]
        for a, b in zip(pts, pts[1:]):
            l = np.hypot(b[0] - a[0], b[1] - a[1])
            if acc + l >= use:
                u = (use - acc) / max(l, 1e-6)
                out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
                break
            out.append(b); acc += l
        d.line([((ox + x * K) * SS, (oy + y * K) * SS) for x, y in out], fill=1.0, width=int(SS * 1.2))
        budget -= L
    # drips start once carving is done
    for dx, dy, L in DRIPS:
        g = smoothstep(9.5 + dx * 0.05, 15.5, t) * L * K
        if g > 0.2:
            x0, y0 = ox + dx * K, oy + dy * K
            d.line([(x0 * SS, y0 * SS), (x0 * SS, (y0 + g) * SS)], fill=0.8, width=int(SS * 0.7))
            d.ellipse([(x0 - 0.8) * SS, (y0 + g - 0.6) * SS, (x0 + 0.8) * SS, (y0 + g + 1.2) * SS], fill=0.8)
    cut = np.asarray(s, np.float32)
    pulse = 0.7 + 0.3 * np.sin(2 * np.pi * t / 1.6) ** 2
    glow_on = smoothstep(9.5, 11.0, t)
    # carved grooves are dark; once complete, they smoulder
    img = np.where(cut > 0, (1 - glow_on) * 0.02 + glow_on * pulse * cut, img)

    out = downsample(img, SS)
    # glow halo
    if glow_on > 0:
        from scipy.ndimage import gaussian_filter
        halo = gaussian_filter(downsample(cut, SS), 2.0) * 0.5 * glow_on * pulse
        out = np.maximum(out, out + halo)
    frames.append(np.clip(out, 0, 1))

finish("06_entity_palm", frames, [DUR] * T, dither=True)
