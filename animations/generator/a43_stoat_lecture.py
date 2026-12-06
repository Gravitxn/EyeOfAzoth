"""#43 Oh for goodness sake. The stoat AGAIN? Fine, I'll listen...
The stoat is back, with a chalkboard and a pointer, and it has prepared a talk.
It points at each line as it appears, takes a bow, and scampers off. The board wipes itself clean."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes
from stoat import draw_stoat

T, DUR, SS = 196, 102, 3
GROUND = 61.0
S = 1.4
BOARD = (68, 5, 184, 50)
LINES = [(3.0, 9, "STOATS: A TALK"), (5.6, 21, "1. WE ARE FAST"), (8.4, 30, "2. WE ARE CUTE"), (11.2, 39, "3. NOW, LISTEN.")]


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = BOARD
    img[y0:y1, x0:x1] = 0.1
    img[y0:y0 + 1, x0:x1] = 0.3; img[y1 - 1:y1, x0:x1] = 0.3
    img[y0:y1, x0:x0 + 1] = 0.3; img[y0:y1, x1 - 1:x1] = 0.3
    img[y1:y1 + 2, x0 + 4:x1 - 4] = 0.2                         # chalk ledge
    img[int(GROUND) + 1:, :] = 0.06
    wipe = smoothstep(17.6, 19.2, t)
    tl = np.zeros((H, W), np.float32)
    target = None
    for k, (t0, y, s) in enumerate(LINES):
        if t >= t0:
            n = int(min(len(s), (t - t0) * 9))
            draw_text(tl, s[:n], x0 + 6, y, v=0.75)
            if t < t0 + 2.6:
                target = (x0 + 6 + min(n, len(s)) * 6 - 3, y + 3)
    rough = (np.random.default_rng(43).random((H, W)) > 0.1)          # chalky texture
    wiped_cols = np.arange(W)[None, :] < x0 + (x1 - x0) * wipe
    img = np.where((tl > 0) & rough & ~wiped_cols, tl, img)
    # the stoat
    if t < 0.6 or t > 17.4:
        st = None
    elif t < 2.0:                     # pops up from below
        rise = keyframes(t, [(0.6, 16.0), (1.2, 0.0)])
        st = dict(x=46, y=GROUND + rise, a=np.pi / 2 * 0.92, head=0.2, gait=None, tail_lift=-0.25)
    elif t < 15.2:                    # lecturing: looking at the board, nodding at us now and then
        nod = 0.25 * np.sin(2 * np.pi * 1.5 * t) * (np.sin(2 * np.pi * 0.2 * t) > 0.6)
        st = dict(x=46, y=GROUND, a=np.pi / 2 * 0.92, head=0.35 + nod, gait=None, tail_lift=-0.25,
                  blink=any(abs(t - b) < 0.08 for b in (4.4, 9.9, 13.6)))
    elif t < 16.4:                    # takes a bow
        b = np.sin(np.pi * smoothstep(15.2, 16.4, t))
        st = dict(x=46, y=GROUND, a=np.pi / 2 * (0.92 - 0.55 * b), head=-0.6 * b, gait=None, tail_lift=-0.25 + 0.6 * b)
    else:                             # scampers off to the left
        u = (t - 16.4) / 1.0
        g = 2 * np.pi * 3 * (t - 16.4)
        st = dict(x=46 - 80 * u, y=GROUND - abs(np.sin(g / 2)) * 3, a=0.12 * np.sin(g), facing=-1,
                  arch=0.6 + 0.6 * np.sin(g), head=0.0, gait=g, tail_lift=0.35)
    if st is not None:
        v, m = draw_stoat(SS, W, H, scale=S, **st)
        vm, mm = downsample(v, SS), downsample(m, SS)
        img = img * (1 - mm) + vm
        if target is not None and 2.0 <= t < 15.2:
            # the pointer, from its paw to the word being written
            px, py = st["x"] + 2.6 * S + 1, st["y"] - 3.4 * S - 13 * S + 1.2 * S
            c = Canvas(SS, 0.0)
            tx = target[0] + 1.5 * np.sin(2 * np.pi * 2 * t)
            c.line([(px, py), (tx, target[1])], 1.0, 0.7)
            img = np.maximum(img, downsample(c.raw(), SS) * 0.6)
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("43_stoat_lecture", frames, [DUR] * T)
