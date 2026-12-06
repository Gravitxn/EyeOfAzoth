"""#1 A futuristic one-person aircraft glides above the rooftops of a cyberpunk city.

Parallax: each layer is a strip that tiles, and slides a whole number of
strip-widths per loop, so the 20 s loop has no seam.
"""
import numpy as np
from PIL import Image, ImageDraw
from oled import W, H, downsample, finish

SS = 2
T = 196
DUR = 102
rng = np.random.default_rng(2077)
HS, WS = H * SS, W * SS


def canvas(width):
    c = Image.new("F", (width * SS, HS), 0.0)   # colour
    a = Image.new("F", (width * SS, HS), 0.0)   # coverage
    return c, a, ImageDraw.Draw(c), ImageDraw.Draw(a)


def rect(dc, da, x0, y0, x1, y1, v, period):
    for off in (0, -period, period):
        box = [(x0 + off) * SS, y0 * SS, (x1 + off) * SS - 1, y1 * SS - 1]
        dc.rectangle(box, fill=v)
        da.rectangle(box, fill=1.0)


def poly(dc, da, pts, v, period=None):
    offs = (0,) if period is None else (0, -period, period)
    for off in offs:
        p = [((x + off) * SS, y * SS) for x, y in pts]
        dc.polygon(p, fill=v)
        if da is not None:
            da.polygon(p, fill=1.0)


def arr(img):
    return np.asarray(img, dtype=np.float32).copy()


# ---------------- sky ----------------
yy = np.linspace(0, 1, HS, dtype=np.float32)[:, None]
sky = np.repeat(0.0 + 0.15 * yy ** 2.0, WS, axis=1)   # haze glows near the horizon
# moon behind the haze
my, mx = np.mgrid[0:HS, 0:WS].astype(np.float32)
d = np.sqrt((my - 13 * SS) ** 2 + (mx - 168 * SS) ** 2) / SS
moon = np.clip(8.5 - d, 0, 1) * (0.24 - 0.10 * np.clip(np.sin(mx / 9.0) * np.cos(my / 7.0), 0, 1))
sky = np.maximum(sky, moon)

# ---------------- far skyline (period 208, 1 strip per loop) ----------------
P_FAR = 208
c, a, dc, da = canvas(P_FAR)
x = 0
far_lights = []
while x < P_FAR - 4:
    w = int(rng.integers(6, 16))
    h = int(rng.integers(14, 34))
    w = min(w, P_FAR - x)
    rect(dc, da, x, H - h, x + w, H, 0.045, P_FAR)
    if rng.random() < 0.35:                      # spire
        sx = x + w // 2
        rect(dc, da, sx, H - h - int(rng.integers(4, 12)), sx + 1, H - h, 0.045, P_FAR)
        far_lights.append((sx, H - h - 12))
    for wy in range(H - h + 3, H - 2, 4):        # dim windows
        for wx in range(x + 2, x + w - 1, 3):
            if rng.random() < 0.18:
                rect(dc, None or da, wx, wy, wx + 1, wy + 1, 0.2, P_FAR)
    x += w + int(rng.integers(0, 3))
far_c, far_a = arr(c), arr(a)

# ---------------- mid layer (period 416, 1 strip per loop) ----------------
P_MID = 416
c, a, dc, da = canvas(P_MID)
x = 0
mid_windows = []   # (x, y, phase, freq) flickering windows
neons = []         # (x, y0, y1, phase)
while x < P_MID - 6:
    w = int(rng.integers(14, 30))
    w = min(w, P_MID - x)
    h = int(rng.integers(20, 44))
    top = H - h
    rect(dc, da, x, top, x + w, H, 0.03, P_MID)
    # stepped roof
    if rng.random() < 0.5:
        rect(dc, da, x + 3, top - 4, x + w - 3, top, 0.03, P_MID)
    # rim light on the left edge, catching the haze
    rect(dc, da, x, top, x + 1, H, 0.16, P_MID)
    # window grid
    lit_p = rng.uniform(0.15, 0.45)
    for wy in range(top + 3, H - 3, 3):
        for wx in range(x + 2, x + w - 2, 3):
            if rng.random() < lit_p:
                v = float(rng.choice([0.28, 0.38, 0.5]))
                rect(dc, da, wx, wy, wx + 2, wy + 1, v, P_MID)
                if rng.random() < 0.06:
                    mid_windows.append((wx, wy, rng.uniform(0, 2 * np.pi), int(rng.integers(3, 9))))
    # vertical neon sign
    if rng.random() < 0.45 and w > 16:
        nx = x + w - 4
        ny0 = top + int(rng.integers(3, 8))
        ny1 = min(H - 6, ny0 + int(rng.integers(10, 20)))
        rect(dc, da, nx - 1, ny0 - 1, nx + 3, ny1 + 1, 0.04, P_MID)
        neons.append((nx, ny0, ny1, rng.uniform(0, 2 * np.pi)))
    x += w + int(rng.integers(1, 6))
mid_c, mid_a = arr(c), arr(a)

# neon glyph columns (drawn per frame so they can flicker)
neon_masks = []
for nx, ny0, ny1, ph in neons:
    m = np.zeros((HS, P_MID * SS), np.float32)
    for gy in range(ny0, ny1, 3):
        pattern = rng.integers(0, 2, size=(2, 2))
        for i in range(2):
            for j in range(2):
                if pattern[i, j]:
                    for off in (0, -P_MID):
                        x0 = (nx + j + off) * SS
                        if 0 <= x0 < P_MID * SS:
                            m[(gy + i) * SS:(gy + i + 1) * SS, x0:x0 + SS] = 1
    # soft glow around the sign
    g = np.zeros_like(m)
    cy = (ny0 + ny1) / 2 * SS
    gx, gy_ = np.meshgrid(np.arange(P_MID * SS), np.arange(HS))
    g = np.exp(-(((gx - (nx + 1) * SS) / (2.5 * SS)) ** 2 + ((gy_ - cy) / ((ny1 - ny0) * SS * 0.8)) ** 2))
    neon_masks.append((m, g * 0.07, ph))

# ---------------- near rooftops (period 416, 2 strips per loop) ----------------
P_NEAR = 416
c, a, dc, da = canvas(P_NEAR)
x = 0
beacons = []
while x < P_NEAR - 8:
    w = int(rng.integers(24, 60))
    w = min(w, P_NEAR - x)
    h = int(rng.integers(7, 19))
    top = H - h
    rect(dc, da, x, top, x + w, H, 0.0, P_NEAR)
    rect(dc, da, x, top, x + w, top + 1, 0.34, P_NEAR)      # parapet catches light
    kind = rng.random()
    if kind < 0.3:      # water tank
        tx = x + int(rng.integers(4, max(5, w - 12)))
        rect(dc, da, tx, top - 9, tx + 8, top - 2, 0.0, P_NEAR)
        poly(dc, da, [(tx - 1, top - 9), (tx + 4, top - 13), (tx + 9, top - 9)], 0.0, P_NEAR)
        for lx in (tx + 1, tx + 6):
            rect(dc, da, lx, top - 2, lx + 1, top, 0.0, P_NEAR)
    elif kind < 0.6:    # antenna mast with a beacon
        ax = x + int(rng.integers(3, max(4, w - 3)))
        ah = int(rng.integers(10, 22))
        rect(dc, da, ax, top - ah, ax + 1, top, 0.02, P_NEAR)
        rect(dc, da, ax - 2, top - ah + 4, ax + 3, top - ah + 5, 0.02, P_NEAR)
        beacons.append((ax, top - ah - 1, rng.uniform(0, 1)))
    else:               # AC units / vents
        for _ in range(int(rng.integers(1, 4))):
            vx = x + int(rng.integers(2, max(3, w - 6)))
            rect(dc, da, vx, top - 3, vx + 5, top, 0.0, P_NEAR)
            rect(dc, da, vx + 1, top - 2, vx + 4, top - 1, 0.07, P_NEAR)
    x += w + int(rng.integers(3, 14))
near_c, near_a = arr(c), arr(a)

# ---------------- rain ----------------
n_drops = 28
drops = [(rng.uniform(0, W), rng.uniform(0, H), int(rng.integers(5, 8)), rng.uniform(0.2, 0.32))
         for _ in range(n_drops)]


def draw_rain(img, t):
    for x0, y0, k, v in drops:
        # falls k screen-heights per loop, slanting left (whole number of wraps)
        y = (y0 + H * 1.5 * k * t / T) % (H * 1.5) - 8
        x = (x0 - 0.35 * H * 1.5 * k * t / T) % W
        for s in range(4):
            py, px = int((y + s) * SS), int((x - 0.35 * s) * SS)
            if 0 <= py < HS - SS and 0 <= px < WS - SS:
                img[py:py + SS, px:px + SS] = np.maximum(img[py:py + SS, px:px + SS], v * (0.5 + s / 6))


# ---------------- the aircraft ----------------
def craft_layer(t):
    c = Image.new("F", (WS, HS), 0.0)
    a = Image.new("F", (WS, HS), 0.0)
    dc, da = ImageDraw.Draw(c), ImageDraw.Draw(a)
    bob = 2.2 * np.sin(2 * np.pi * 2 * t / T) + 0.8 * np.sin(2 * np.pi * 5 * t / T + 1)
    drift = 6 * np.sin(2 * np.pi * 1 * t / T)
    cx, cy = 74 + drift, 23 + bob
    pitch = 0.05 * np.cos(2 * np.pi * 2 * t / T)

    def P(px, py):
        px, py = px * 1.3, py * 1.3
        rx = px * np.cos(pitch) - py * np.sin(pitch)
        ry = px * np.sin(pitch) + py * np.cos(pitch)
        return (cx + rx, cy + ry)

    # light trail from the thruster (behind everything on the craft)
    trail = np.zeros((HS, WS), np.float32)
    # hull: sleek wedge, nose to the right
    hull = [P(17, 0), P(9, -3), P(-6, -4), P(-15, -2), P(-16, 1), P(-6, 3), P(10, 2)]
    poly(dc, da, hull, 0.34)
    # belly shadow
    poly(dc, None, [P(16, 0.5), P(10, 2), P(-6, 3), P(-15, 1.2), P(-6, 1.5)], 0.14)
    # top highlight
    poly(dc, None, [P(9, -3), P(-6, -4), P(-6, -3.2), P(8, -2.3)], 0.7)
    # canopy
    poly(dc, da, [P(8, -3), P(3, -6.5), P(-3, -6.5), P(-5, -4)], 0.6)
    poly(dc, None, [P(5, -4), P(2, -6), P(-1, -6), P(-1, -4.5)], 1.0)
    # tail fin and stub wing
    poly(dc, da, [P(-9, -3.5), P(-14, -9), P(-16, -9), P(-14, -2)], 0.4)
    poly(dc, da, [P(2, 2.5), P(-8, 6), P(-12, 6), P(-6, 2.5)], 0.26)
    c_arr, a_arr = arr(c), arr(a)

    # thruster glow (flickers)
    tx, ty = P(-16.5, 0)
    fl = 0.8 + 0.2 * np.sin(2 * np.pi * 37 * t / T) * np.sin(2 * np.pi * 23 * t / T)
    gy, gx = np.mgrid[0:HS, 0:WS].astype(np.float32)
    dx = (gx / SS - tx)
    dy = (gy / SS - ty)
    core = np.exp(-((dx / 2.2) ** 2 + (dy / 1.3) ** 2)) * fl
    streak = np.exp(-(dy / 0.9) ** 2) * np.clip(1 + dx / 40, 0, 1) * (dx < 0) * 0.45
    trail = np.maximum(core, streak)
    # under-glow lights the air below the craft a touch
    under = np.exp(-(((gx / SS - cx) / 14) ** 2 + ((gy / SS - cy - 6) / 4) ** 2)) * 0.06
    # blinking nav light on the fin tip (2 short blinks every 2 s)
    phase = (t * DUR) % 2000
    nav = 1.0 if (phase < 120 or 300 < phase < 420) else 0.0
    nx_, ny_ = P(-15, -9.5)
    navl = np.exp(-((gx / SS - nx_) ** 2 + (gy / SS - ny_) ** 2) / 0.7) * nav
    return c_arr, a_arr, trail, under, navl


def roll(layer, period, loops, t):
    shift = int(round(period * SS * loops * t / T)) % (period * SS)
    tiled = np.roll(layer, -shift, axis=1)
    reps = int(np.ceil(WS / tiled.shape[1]))
    return np.tile(tiled, (1, reps))[:, :WS]


frames = []
for t in range(T):
    img = sky.copy()
    # far
    fc, fa = roll(far_c, P_FAR, 1, t), roll(far_a, P_FAR, 1, t)
    img = img * (1 - fa) + fc * fa
    # far beacons blink slowly
    for bx, by, in far_lights[:6]:
        pass
    # mid
    mc, ma = roll(mid_c, P_MID, 1, t), roll(mid_a, P_MID, 1, t)
    img = img * (1 - ma) + mc * ma
    for m, g, ph in neon_masks:
        flick = 0.75 + 0.25 * np.sign(np.sin(2 * np.pi * 9 * t / T + ph) + 0.6)
        mm, gg = roll(m, P_MID, 1, t), roll(g, P_MID, 1, t)
        img = np.maximum(img + gg * flick, mm * 0.95 * flick)
    for wx, wy, ph, f in mid_windows:
        on = np.sin(2 * np.pi * f * t / T + ph) > 0
        sx = (wx * SS - int(round(P_MID * SS * t / T))) % (P_MID * SS)
        if sx < WS - 2 * SS:
            img[wy * SS:(wy + 1) * SS, sx:sx + 2 * SS] = 0.55 if on else 0.05
    draw_rain(img, t)
    # craft
    cc, ca, trail, under, navl = craft_layer(t)
    img = np.maximum(img + under, trail)
    img = img * (1 - ca) + cc * ca
    img = np.maximum(img, navl)
    # near rooftops pass in front of the trail's lower glow
    nc, na = roll(near_c, P_NEAR, 2, t), roll(near_a, P_NEAR, 2, t)
    img = img * (1 - na) + nc * na
    for bx, by, ph in beacons:
        if ((t / T * 10 + ph) % 1.0) < 0.12:     # beacons blink 10 times per loop
            sx = (bx * SS - int(round(P_NEAR * SS * 2 * t / T))) % (P_NEAR * SS)
            if sx < WS - SS:
                img[by * SS:(by + 1) * SS, sx:sx + SS] = 0.9
    frames.append(downsample(np.clip(img, 0, 1), SS))

finish("01_cyberpunk_flyover", frames, [DUR] * T, dither=False)
