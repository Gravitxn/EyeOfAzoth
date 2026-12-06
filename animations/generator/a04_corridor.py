"""#4 An endless hallway, first person. The door at the end opens onto... the start.
The loop IS the joke: walking through the door lands you back at frame 0.
Original hallway; no game assets or lines used."""
import numpy as np
from oled import W, H, downsample, finish, draw_text, ease, smoothstep

T, DUR, SS = 196, 102, 2
ZEND = 7.0
FOC = 70.0          # focal length in output px
hs, ws = H * SS, W * SS
yy, xx = np.mgrid[0:hs, 0:ws].astype(np.float32)
U = ((xx + 0.5) / SS - W / 2) / FOC
V = (H / 2 - 4 - (yy + 0.5) / SS) / FOC

FRAMES_Z = [(-1, 2.2), (1, 3.4), (-1, 4.6)]   # (wall side, z) of picture frames


def render(t_s, f):
    walk = ease(min(1.0, t_s / 18.6))
    zc = walk * (ZEND - 1.0)
    step = 2 * np.pi * 1.6 * t_s
    bx = 0.03 * np.sin(step / 2)
    by = 0.025 * np.abs(np.sin(step / 2)) - 0.1
    ox, oy = bx, by

    INF = 1e9
    # wall hits
    tL = np.where(U < -1e-6, (-1 - ox) / np.minimum(U, -1e-6), INF)
    tR = np.where(U > 1e-6, (1 - ox) / np.maximum(U, 1e-6), INF)
    tF = np.where(V < -1e-6, (-1 - oy) / np.minimum(V, -1e-6), INF)
    tC = np.where(V > 1e-6, (0.9 - oy) / np.maximum(V, 1e-6), INF)
    tE = np.full_like(U, ZEND - zc)
    stack = np.stack([tL, tR, tF, tC, tE])
    which = np.argmin(stack, axis=0)
    tt = np.min(stack, axis=0)
    px, py, pz = ox + U * tt, oy + V * tt, zc + tt

    alb = np.zeros_like(U)
    # floor boards
    fl = which == 2
    board = np.abs(((px + 1) / 0.28) % 1 - 0.5) > 0.45
    alb = np.where(fl, 0.42 - 0.18 * board - 0.04 * ((np.floor((px + 1) / 0.28) % 2)), alb)
    # walls
    wl = (which == 0) | (which == 1)
    wall = np.where(py < -0.35, 0.34, 0.5)
    wall = np.where(np.abs(py + 0.35) < 0.025, 0.75, wall)           # dado rail
    wall = np.where(py < -0.88, 0.22, wall)                             # skirting
    side = np.where(which == 0, -1, 1)
    for s_, zf in FRAMES_Z:
        inside = (side == s_) & (np.abs(pz - zf) < 0.32) & (py > 0.02) & (py < 0.5)
        border = inside & ((np.abs(pz - zf) > 0.26) | (py < 0.07) | (py > 0.45))
        wall = np.where(inside, np.where(border, 0.8, 0.12), wall)
    # a side door on the left
    sd = (which == 0) & (np.abs(pz - 5.6) < 0.4) & (py < 0.55)
    sd_frame = sd & ((np.abs(pz - 5.6) > 0.34) | (py > 0.49))
    wall = np.where(sd, np.where(sd_frame, 0.7, 0.28), wall)
    alb = np.where(wl, wall, alb)
    # ceiling
    alb = np.where(which == 3, 0.3, alb)
    # end wall with the door
    ew = which == 4
    door_open = smoothstep(15.2, 17.2, t_s)
    in_door = (np.abs(px) < 0.42) & (py < 0.6)
    frame_ = in_door & ((np.abs(px) > 0.36) | (py > 0.54))
    endc = np.where(in_door, np.where(frame_, 0.75, 0.3), 0.46)
    # door swings inward: the open part shows darkness
    leaf_edge = -0.36 + 0.72 * (1 - door_open)
    void = in_door & ~frame_ & (px > leaf_edge)
    endc = np.where(void, 0.0, endc)
    knob = in_door & (np.abs(px - (leaf_edge - 0.08)) < 0.03) & (np.abs(py + 0.1) < 0.03) & (door_open < 0.95)
    endc = np.where(knob, 0.95, endc)
    alb = np.where(ew, endc, alb)

    # light: a bare bulb on a cord, swinging, flickers once
    lx = 0.28 * np.sin(2 * np.pi * t_s / 5.0)
    lz = 3.6 + 0.15 * np.cos(2 * np.pi * t_s / 5.0)
    ly = 0.55
    on = 1.0
    if 11.6 < t_s < 12.0 or 12.2 < t_s < 13.4:
        on = 0.08
    d2 = (px - lx) ** 2 + (py - ly) ** 2 + (pz - lz) ** 2
    lit = alb * (0.03 + on * 1.15 / (1 + d2 * 0.6))
    lit = np.where(void, 0.0, lit)

    img = downsample(lit, SS)

    # the bulb itself (projected)
    if lz > zc + 0.2:
        sx = W / 2 + FOC * (lx - ox) / (lz - zc)
        sy = H / 2 - 4 - FOC * (ly - oy) / (lz - zc)
        cy_top = H / 2 - 4 - FOC * (0.9 - oy) / (lz - zc)
        r = max(0.8, 2.2 / (lz - zc))
        gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
        img = np.maximum(img, np.exp(-((gx - sx) ** 2 + (gy - sy) ** 2) / (r * r)) * (0.4 + 0.6 * on))
        # cord
        x0 = int(round(W / 2 + FOC * (0 - ox) / (lz - zc)))
        for yy_ in range(max(0, int(cy_top)), max(0, int(sy - r))):
            u = (yy_ - cy_top) / max(1, (sy - cy_top))
            xi = int(round(x0 + (sx - x0) * u))
            if 0 <= xi < W and 0 <= yy_ < H:
                img[yy_, xi] = max(img[yy_, xi], 0.25 * (0.3 + 0.7 * on))

    # someone in the doorway while the light is out
    if 12.2 < t_s < 13.4 and door_open < 0.05:
        pass
    if 12.2 < t_s < 13.4:
        dz = ZEND - 0.3 - zc
        cx = W / 2 + FOC * (0.0 - ox) / dz
        top = H / 2 - 4 - FOC * (0.35 - oy) / dz
        feet = H / 2 - 4 - FOC * (-1 - oy) / dz
        hgt = feet - top
        gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
        head = ((gx - cx) / (hgt * 0.1)) ** 2 + ((gy - top - hgt * 0.1) / (hgt * 0.11)) ** 2 < 1
        body = (np.abs(gx - cx) < hgt * (0.16 - 0.04 * (gy - top) / hgt)) & (gy > top + hgt * 0.2) & (gy < feet)
        fig = head | body
        img = np.where(fig, 0.0, img)
        rim = fig & ~np.roll(fig, 1, axis=1)
        img = np.where(rim, 0.3, img)

    # words, while it's dark
    if 12.0 < t_s < 15.0:
        a = smoothstep(12.0, 12.6, t_s) * (1 - smoothstep(14.4, 15.0, t_s))
        msg = "WHICH OF US CAME THROUGH?"
        draw_text(img, msg, (W - len(msg) * 6 + 1) / 2, H - 10, v=0.9 * a)

    # pass through the door -> black -> the start again
    fade = smoothstep(0.0, 0.9, t_s) * (1 - smoothstep(18.9, 19.9, t_s))
    return np.clip(img * fade, 0, 1)


frames = [render(f * DUR / 1000.0, f) for f in range(T)]
finish("04_corridor", frames, [DUR] * T, dither=True)
