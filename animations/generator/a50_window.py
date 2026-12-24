"""#50 They look in the window. They can't see me, but I can see them.
We're in a dark room. Outside: a lamp-lit street, snow falling. Someone walks past. Another stops,
turns, comes right up to the glass, cups their hands round their eyes and peers in, breath fogging the pane.
Left. Right. Nothing. They leave."""
import numpy as np
import human
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, capsule

T, DUR, SS = 196, 102, 3
WX0, WY0, WX1, WY1 = 30.0, 3.0, 178.0, 52.0
LAMP = (150.0, 12.0)
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
STREET = 44.0


def walker(c, x, s, phase, facing=1):
    """Someone walking, or standing if phase is None. Feet at STREET (lower when closer), scale s."""
    human.side(c, x, STREET + (s - 0.5) * 10, 31 * s, phase=phase, facing=facing, coat=True, lean=0.06)


def bust(c, x, y):
    """Up at the glass: head and shoulders, hands cupped round the eyes."""
    c.poly(spline([(x - 33, 66), (x - 29, 55), (x - 20, 49.5), (x - 8, 46), (x - 4.2, 42), (x + 4.2, 42), (x + 8, 46), (x + 20, 49.5),
                   (x + 29, 55), (x + 33, 66)], n=8), 1.0)
    c.poly(spline([(x, y - 10.5), (x + 5.6, y - 8.6), (x + 7.6, y - 3), (x + 7.0, y + 3), (x + 4.6, y + 8), (x, y + 10.4),
                   (x - 4.6, y + 8), (x - 7.0, y + 3), (x - 7.6, y - 3), (x - 5.6, y - 8.6)], n=8), 1.0)
    capsule(c, (x, y + 6), (x, 45), 3.9, 4.6, 1.0)
    for k in (-1, 1):
        wrist = (x + k * 13.0, y + 7.5)
        capsule(c, (x + k * 23, 66), wrist, 4.0, 2.3, 1.0)                          # forearm
        capsule(c, wrist, (x + k * 11.6, y + 1.0), 2.5, 2.9, 1.0)                   # heel of the hand
        for i, (dx, dy) in enumerate(((13.4, -7.6), (11.6, -9.0), (9.6, -9.2), (7.8, -8.0))):    # fingers curling over the brow
            mid = (x + k * (12.6 - i * .9), y - 3.6 - i * .5)
            capsule(c, (x + k * (12.4 - i * .8), y + .5), mid, 1.1, 1.0, 1.0); capsule(c, mid, (x + k * dx, y + dy), 1.0, .8, 1.0)


def frame(f):
    t = f * DUR / 1000.0
    # outside: opposite houses with lit windows, the lamp, the pavement
    out_img = 0.05 + 0.04 * (GY / H)
    for hx0, hw, hh in ((32, 36, 16), (72, 30, 22), (106, 40, 14), (150, 30, 20)):
        house = (GX > hx0) & (GX < hx0 + hw) & (GY > STREET - 6 - hh) & (GY < STREET - 6)
        out_img = np.where(house, 0.08, out_img)
        for wxx in range(hx0 + 4, hx0 + hw - 4, 9):
            win = (GX > wxx) & (GX < wxx + 4) & (GY > STREET - hh) & (GY < STREET - hh + 4)
            out_img = np.where(win & ((wxx * 7 + hx0) % 3 != 0), 0.35, out_img)
    pool = np.exp(-(((GX - LAMP[0]) / 28) ** 2 + ((GY - STREET) / 9) ** 2))
    cone = np.exp(-((GX - LAMP[0]) / (2 + (GY - LAMP[1]) * 0.6)) ** 2) * (GY > LAMP[1]) * 0.18
    out_img = np.where(GY > STREET - 6, 0.07 + 0.3 * pool, out_img) + cone
    out_img = np.where((np.abs(GX - LAMP[0] - 6) < 0.6) & (GY > LAMP[1]) & (GY < STREET), 0.15, out_img)
    out_img = np.maximum(out_img, np.exp(-(((GX - LAMP[0]) / 2) ** 2 + ((GY - LAMP[1]) / 1.4) ** 2)))
    # people: a passer-by far off, then the one who looks in
    c = Canvas(SS, 0.0)
    if t < 6.0:
        walker(c, keyframes(t, [(0.0, 20.0), (6.0, 190.0)]), 0.5, 2 * np.pi * 1.25 * t)
    if 4.4 < t < 18.0:
        x = keyframes(t, [(4.4, 200.0), (7.0, 112.0), (14.2, 104.0), (18.0, 10.0)])
        s = keyframes(t, [(4.4, 0.55), (7.2, 0.55), (8.8, 1.65), (14.0, 1.65), (15.4, 0.55), (18.0, 0.55)])
        walking = t < 7.2 or t > 15.2
        if s < 1.2:
            walker(c, x, s, 2 * np.pi * 1.25 * t if walking else None, facing=-1)
        else:                                            # up at the glass: head and cupped hands
            look = 3 * np.sin(2 * np.pi * 0.35 * (t - 9.2)) * smoothstep(9.2, 9.8, t)
            hx_, hy_ = x + look, 29.0
            bust(c, hx_, hy_)
    people = c.raw()
    rim = np.clip(people - np.roll(people, -2 * SS, axis=1), 0, 1) * (0.4 + 1.2 * np.exp(-((GX - LAMP[0]) / 50) ** 2))      # lamp catching their edges
    out_img = np.where(people > 0.5, 0.015 + 0.25 * rim, out_img)
    # their breath fogging the glass
    fog = 0.0
    if 9.0 < t < 15.0:
        k = smoothstep(9.0, 9.6, t) * (1 - smoothstep(14.0, 15.0, t))
        br = 0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t)
        fog = np.exp(-(((GX - 106) / 7) ** 2 + ((GY - 38) / 3.5) ** 2)) * 0.07 * k * br
    out_img = out_img + fog
    # snow outside
    inwin = (GX > WX0) & (GX < WX1) & (GY > WY0) & (GY < WY1)
    img = np.where(inwin, out_img, 0.02)
    bars = inwin & ((np.abs(GX - (WX0 + WX1) / 2) < 1.0) | (np.abs(GY - 26) < 0.8))
    img = np.where(bars, 0.03, img)
    img = np.where((GY > WY1) & (GY < WY1 + 3) & (GX > WX0 - 3) & (GX < WX1 + 3), 0.08, img)   # the sill
    out = downsample(np.clip(img, 0, 1), SS)
    r = np.random.default_rng(50)
    for _ in range(60):
        x0, y0, k = r.uniform(WX0, WX1), r.uniform(WY0, WY1), r.integers(1, 3)
        y = WY0 + (y0 - WY0 + f / T * (WY1 - WY0) * k) % (WY1 - WY0)
        x = x0 + 2 * np.sin(2 * np.pi * (f / T * 2 + x0 / 20))
        if WX0 < x < WX1:
            out[int(y), int(x)] = max(out[int(y), int(x)], 0.45)
    return out


frames = [frame(f) for f in range(T)]
finish("50_window", frames, [DUR] * T)
