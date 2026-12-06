"""#23 Messages on a notepad. Unfamiliar, but in my handwriting...
A pen writes, line by line, getting shakier. Then it stops. The page tears away to a blank one."""
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from oled import W, H, Canvas, downsample, finish, smoothstep, draw_text, capsule

T, DUR, SS = 196, 102, 3
X0 = 34
# (start s, end s, baseline y, text, shakiness)
LINES = [(1.0, 4.0, 4, "DON'T ANSWER IT.", 0.3),
         (4.6, 8.0, 18, "IT KNOWS YOUR NAME.", 0.55),
         (9.0, 12.4, 32, "I DON'T REMEMBER", 0.9),
         (12.9, 15.6, 46, "WRITING THIS.", 1.4)]


def ink_line(text, y, shake, seed):
    """Pixel font -> slanted, wobbly, rounded 'handwriting' at supersampled resolution."""
    base = np.zeros((H, W), np.float32)
    draw_text(base, text, X0, y + 2, v=1.0, spacing=1)
    big = np.kron(base, np.ones((SS, SS), np.float32))
    yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6, 3)
    slant = 0.28
    wob_y = shake * SS * (0.7 * np.sin(xx / (9 * SS) + ph[0]) + 0.4 * np.sin(xx / (3.1 * SS) + ph[1]))
    wob_x = shake * SS * 0.5 * np.sin(yy / (2.3 * SS) + xx / (13 * SS) + ph[2])
    src_y = yy + wob_y
    src_x = xx + slant * (yy - (y + 9) * SS) + wob_x
    warped = map_coordinates(big, [src_y, src_x], order=1, mode="constant")
    return np.clip(gaussian_filter(warped, 0.6 * SS) * 1.8, 0, 1)


INK = [ink_line(s, y, sh, k) for k, (_, _, y, s, sh) in enumerate(LINES)]
xs_full = (np.arange(W * SS, dtype=np.float32) + 0.5) / SS


def paper(lift=0.0):
    yy = (np.arange(H * SS, dtype=np.float32)[:, None] + 0.5) / SS
    p = 0.44 + 0.05 * (1 - yy / H) + np.zeros((1, W * SS), np.float32)
    for ly in range(14, H, 14):
        p -= 0.1 * np.exp(-((yy - ly) / 0.35) ** 2)                    # faint ruled lines
    p -= 0.12 * np.exp(-((xs_full[None, :] - 30) / 0.35) ** 2)         # margin line
    return p


PAPER = paper()


def frame(f):
    t = f * DUR / 1000.0
    img = PAPER.copy()
    pen = None
    for (t0, t1, y, s, sh), ink in zip(LINES, INK):
        if t < t0:
            continue
        end_x = X0 + len(s) * 6 + 6
        px = X0 + (end_x - X0) * min(1.0, (t - t0) / (t1 - t0))
        reveal = (xs_full < px)[None, :]
        img = img * (1 - 0.92 * ink * reveal)
        if t0 <= t < t1:
            bob = 1.5 * np.sin(2 * np.pi * 5 * t) * (0.6 + sh)
            pen = (px + 1, y + 7 + bob)
    # the pen: a dark barrel coming in from the bottom right
    out_img = img
    if pen is None:
        rest = (150.0, 60.0) if t < 1.0 or t > 15.6 else (X0 + 100.0, 54.0)
        pen = rest
    pc = Canvas(SS, 0.0)
    tipx, tipy = pen
    capsule(pc, (tipx, tipy), (tipx + 18, tipy + 26), 0.6, 2.6, 1.0)
    pm = pc.raw()
    out_img = out_img * (1 - pm) + pm * 0.1
    shadow = Canvas(SS, 0.0); capsule(shadow, (tipx + 3, tipy + 2), (tipx + 22, tipy + 28), 0.8, 3.0, 1.0)
    out_img = out_img * (1 - 0.25 * shadow.raw() * (1 - pm))
    out = downsample(np.clip(out_img, 0, 1), SS)
    # the page tears off upwards to a clean sheet
    if t > 17.6:
        u = smoothstep(17.6, 19.4, t)
        cut = int(H * (1 - u))
        fresh = downsample(PAPER, SS)
        torn = np.zeros_like(out)
        if cut > 0:
            src = np.linspace(0, H - 1, cut).astype(int)                 # squashed as it lifts away
            torn[:cut] = out[src] * (0.9 - 0.4 * u)
        out = np.where(np.arange(H)[:, None] < cut, torn, fresh)
        out[max(cut - 1, 0):cut + 1] = 0.05 if cut > 0 else out[0:1]
    out *= smoothstep(-0.2, 0.5, t) if t < 0.5 else 1.0
    return out


frames = [frame(f) for f in range(T)]
finish("23_notepad", frames, [DUR] * T)
