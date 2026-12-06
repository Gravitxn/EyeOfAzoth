"""#53 The safe room. (Corridor series: survival-horror mood, original scene.)
A quiet room with a warm lamp, a typewriter, a storage chest in the shadows. The carriage clacks
along, the bell dings, the paper feeds: REST NOW. / YOU ARE SAFE / FOR A WHILE.  Then just the lamp."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, lit, spline

T, DUR, SS = 196, 102, 3
HEADX, LINEY = 104, 24                     # where the next letter is struck, and the typing line on the paper
LINES = [(1.0, "REST NOW."), (4.4, "YOU ARE SAFE"), (8.0, "FOR A WHILE.")]
CPS = 4.5
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def typing_state(t):
    """(lines done, chars into current line, carriage-return progress, last strike time)."""
    done, cur, ret, strike = 0, 0, 0.0, -9.0
    for k, (t0, s) in enumerate(LINES):
        end = t0 + len(s) / CPS
        if t >= t0:
            n = int(min(len(s), (t - t0) * CPS))
            done, cur = k, n
            strike = t0 + (n - 1) / CPS if n > 0 else -9.0
            if t > end + 0.3:
                ret = smoothstep(end + 0.3, end + 0.8, t)
                if ret >= 1:
                    done, cur = k + 1, 0
    return done, cur, ret, strike


def frame(f):
    t = f * DUR / 1000.0
    lamp = 0.9 + 0.06 * np.sin(2 * np.pi * 0.7 * t) + 0.04 * np.sin(2 * np.pi * 3.3 * t)
    pool = np.exp(-(((GX - 70) / 70) ** 2 + ((GY - 30) / 38) ** 2)) * lamp
    img = 0.03 + 0.1 * pool
    img = np.where(GY > 50, 0.09 + 0.12 * pool, img)                     # the desk
    # storage chest in the shadows on the right
    c = Canvas(SS, 0.0)
    c.rect(150, 30, 180, 50, 1.0)
    chest = c.raw()
    img = np.where(chest > 0.5, 0.06 + 0.04 * (GY < 33) + 0.03 * (np.abs(GX - 165) < 1.5), img)
    # the lamp (left), shade and glowing bulb
    lc = Canvas(SS, 0.0); lc.poly([(26, 14), (44, 14), (40, 4), (30, 4)], 1.0); lc.rect(34, 14, 36, 50, 1.0); lc.rect(28, 48, 42, 51, 1.0)
    lm = lc.raw()
    img = np.where(lm > 0.5, 0.12 + 0.25 * (GY < 14) * lamp, img)
    img = np.maximum(img, lamp * np.exp(-(((GX - 35) / 3) ** 2 + ((GY - 15.5) / 1.4) ** 2)))
    done, cur, ret, strike = typing_state(t)
    # the paper: moves left as letters are typed, back right on return; feeds up a line each return
    pull = smoothstep(16.6, 18.6, t)
    feed = 9 * (done + ret) + 60 * pull
    shift = -6 * cur + 6 * cur * ret if ret < 1 else 0
    px0 = HEADX - 3 + shift
    pw = 86
    paper = (GX > px0) & (GX < px0 + pw) & (GY < 36) & (GY > -20)
    img = np.where(paper, (0.33 + 0.09 * pool) * (GY > 0), img)
    # the typewriter body, keys and platen
    tc = Canvas(SS, 0.0)
    tc.poly(spline([(70, 50), (68, 40), (74, 34), (134, 34), (140, 40), (138, 50)], n=5), 1.0)
    tc.rect(px0 - 8, 31, px0 + pw + 8, 36, 1.0)                           # carriage and platen roller
    tm = tc.raw()
    tv = lit(tm, light=(-0.7, -0.6, 0.5), blur=1.5 * SS, base=1.0, amb=0.25) * (0.3 + 0.25 * pool)
    img = img * (1 - tm) + tm * tv
    out = downsample(np.clip(img, 0, 1), SS)
    # the keys: rows of little round tops; one dips with each strike
    r = np.random.default_rng(int(strike * 10) if strike > 0 else 0)
    hot = r.integers(0, 33) if abs(t - strike) < 0.12 else -1
    k = 0
    for row, (y, n, x0) in enumerate(((39, 11, 78), (43, 11, 80), (47, 11, 82))):
        for i in range(n):
            x = x0 + i * 5
            out[y + (1 if k == hot else 0), x:x + 3] = 0.12 if k == hot else 0.32
            k += 1
    # typed text on the paper
    tl = np.zeros((H, W), np.float32)
    for i, (t0, s) in enumerate(LINES):
        if i < done or (i == done and cur > 0):
            n = len(s) if i < done else cur
            y = LINEY - 9 * (done - i) - 9 * ret * (i <= done) * (1 if i == done else 0) - 60 * pull
            if i < done:
                y = LINEY - 9 * (done - i) - 9 * ret - 60 * pull
            xs = px0 + 3
            draw_text(tl, s[:n], xs, y, v=1.0)
    out = np.where((tl > 0) & (np.arange(H)[:, None] < 31), 0.06, out)
    # the bell: a little flash at the end of each line
    for t0, s in LINES:
        end = t0 + len(s) / CPS
        b = np.exp(-((t - end - 0.2) / 0.1) ** 2)
        out[30:32, 142:145] = np.maximum(out[30:32, 142:145], 0.9 * b)
    fade = smoothstep(0.0, 0.6, t) * (1 - smoothstep(19.2, 19.95, t))
    return np.clip(out * fade, 0, 1)


frames = [frame(f) for f in range(T)]
finish("53_save_room", frames, [DUR] * T)
