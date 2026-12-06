"""#39 Urgh, more cards. What now?
A deck splits and riffle-shuffles itself, squares up, deals five cards face down,
then turns them over one at a time: W H A T ?   Then they slide home."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, rot

T, DUR, SS = 196, 102, 3
CW, CH = 18.0, 26.0
DECK = (104.0, 34.0)
SLOTS = [40.0, 72.0, 104.0, 136.0, 168.0]
LET = "WHAT?"
N = 14


def card(c, cx, cy, ang=0.0, flip=1.0, face=None, letters=None, k=None):
    """flip: 1 = back fully visible, 0 = edge-on, -1 = face up."""
    hw = CW / 2 * max(abs(flip), 0.05)
    pts = rot([(cx - hw, cy - CH / 2), (cx + hw, cy - CH / 2), (cx + hw, cy + CH / 2), (cx - hw, cy + CH / 2)], cx, cy, ang)
    if flip > 0:
        c.poly(pts, 0.3)
        inner = rot([(cx - hw * 0.8, cy - CH / 2 + 2), (cx + hw * 0.8, cy - CH / 2 + 2), (cx + hw * 0.8, cy + CH / 2 - 2),
                     (cx - hw * 0.8, cy + CH / 2 - 2)], cx, cy, ang)
        c.poly(inner, 0.17)
        c.line([inner[0], inner[2]], 0.3, 0.5); c.line([inner[1], inner[3]], 0.3, 0.5)
    else:
        c.poly(pts, 0.6)
        if letters is not None and abs(flip) > 0.6:
            letters.append((cx, cy, k))


def frame(f):
    t = f * DUR / 1000.0
    c = Canvas(SS, 0.0)
    gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32) / SS
    table = 0.04 + 0.04 * np.exp(-(((gx - 104) / 80) ** 2 + ((gy - 34) / 30) ** 2))
    letters = []
    split = smoothstep(1.0, 2.0, t) * (1 - smoothstep(2.2, 4.4, t))
    dealt = [smoothstep(5.4 + i * 0.75, 6.0 + i * 0.75, t) * (1 - smoothstep(17.4 + i * 0.12, 18.4 + i * 0.12, t)) for i in range(5)]
    flips = [smoothstep(10.0 + i * 0.75, 10.5 + i * 0.75, t) * (1 - smoothstep(16.8, 17.3, t)) for i in range(5)]
    # the deck: during the riffle, cards fall alternately from the two halves into the middle
    if t < 2.2:
        for i in range(N):
            side = -1 if i < N // 2 else 1
            x = DECK[0] + side * 18 * split
            card(c, x, DECK[1] - (i % (N // 2)) * 0.5 - (0 if split > 0 else i * 0.0), side * 0.25 * split)
    elif t < 4.6:
        u = (t - 2.2) / 2.2
        fallen = int(u * N)
        left = [i for i in range(N // 2)]; right = [i for i in range(N // 2)]
        for i in range(N - fallen):                               # what's left in the halves
            side = -1 if i % 2 == 0 else 1
            card(c, DECK[0] + side * 18 * max(split, 0.5), DECK[1] - (i // 2) * 0.5, side * 0.2)
        for i in range(fallen):
            card(c, DECK[0], DECK[1] - i * 0.4, 0.04 * ((i % 2) * 2 - 1))
    else:
        remaining = N - sum(1 for d in dealt if d > 0.01)
        for i in range(remaining):
            card(c, DECK[0], DECK[1] - i * 0.4, 0.0)
    # dealt cards: slide to their slots with a little spin, then turn over
    for i in range(5):
        d = dealt[i]
        if d <= 0.01:
            continue
        x = DECK[0] + (SLOTS[i] - DECK[0]) * d
        y = DECK[1] - N * 0.4 + 6 * np.sin(np.pi * d) * 0
        ang = 0.6 * np.sin(np.pi * d) * (1 if i % 2 else -1)
        fl = flips[i]
        card(c, x, y + 2 * fl, ang, flip=np.cos(np.pi * fl), letters=letters, k=i)
    img = np.where(c.raw() > 0, c.raw(), table)
    out = downsample(np.clip(img, 0, 1), SS)
    for cx, cy, k in letters:
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, LET[k], cx - 5, cy - 7, v=1.0, scale=2)
        out = np.where(tl > 0, 0.08, out)
    return out


frames = [frame(f) for f in range(T)]
finish("39_more_cards", frames, [DUR] * T)
