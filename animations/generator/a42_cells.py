"""#42 Let's keep moving. She has to be in one of these jail cells...
Torchlight sliding along a row of cells as we walk. A cot. Chains. HELP scratched on a wall.
Someone crouched in a corner, who turns to look. An open door. Then a hand shoots through the bars."""
import numpy as np
import human
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, spline, lit, capsule

T, DUR, SS = 196, 102, 3
CELL = 52.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def frame(f):
    t = f * DUR / 1000.0
    cam = keyframes(t, [(0.0, -20.0), (17.0, 225.0), (20.0, 225.0)])
    walk = np.sin(2 * np.pi * 1.6 * t) * (t < 17.0)
    bob = 0.8 * abs(walk)
    X = lambda wx: wx - cam
    c = Canvas(SS, 0.0)
    c.rect(0, 0, W, H, 0.12)                                         # back walls
    for k in range(7):                                               # cell dividing walls
        x = X(k * CELL)
        c.rect(x - 3, 0, x + 3, 64, 0.2)
    c.rect(0, 52 + bob, W, 64, 0.16)                                 # floor
    fig = Canvas(SS, 0.0)
    # cell 0: a cot and a bucket
    c.rect(X(8), 40, X(36), 43, 0.3); c.rect(X(9), 43, X(11), 52, 0.25); c.rect(X(33), 43, X(35), 52, 0.25)
    c.poly([(X(41), 52), (X(47), 52), (X(46.5), 45), (X(41.5), 45)], 0.28)
    # cell 1: chains hanging from rings
    for cxw in (CELL + 16, CELL + 34):
        for k in range(9):
            sway = 0.6 * np.sin(t * 1.3 + k * 0.6 + cxw)
            c.ellipse(X(cxw) + sway * k * 0.15, 12 + k * 3.2, 1.1, 1.6, 0.35)
    # cell 3: someone crouched in the far corner, head turning as the light finds them
    look = smoothstep(9.8, 10.6, t)
    hx = X(3 * CELL + 34)
    nod = 2.2 * look                                       # sitting against the wall, hugging their knees
    fig.poly(spline([(hx + 9, 53), (hx + 9.5, 42), (hx + 7, 34.5), (hx + 2, 32), (hx - 2, 35), (hx - 1, 44), (hx - 3, 53)], n=6), 1.0)   # back
    capsule(fig, (hx + 3, 50.5), (hx - 7.5, 39.0), 3.0, 2.3, 1.0); capsule(fig, (hx - 7.5, 39.0), (hx - 9.0, 51.0), 2.3, 1.6, 1.0)        # thigh, shin
    capsule(fig, (hx - 9.5, 51.8), (hx - 13.0, 52.2), 1.4, 1.0, 1.0)
    fig.poly(spline([(hx - .5 - nod, 20.5), (hx + 3.6 - nod * .7, 22.2), (hx + 4.4 - nod * .6, 27), (hx + 3.0, 32.5), (hx - 1.6 - nod * .5, 31.8),
                     (hx - 4.2 - nod, 29.8), (hx - 4.6 - nod, 25.6), (hx - 3.6 - nod, 22.0)], n=6), 1.0)                                   # head
    arm = Canvas(SS, 0.0); capsule(arm, (hx + 4, 36.5), (hx - 1.5, 44.5), 1.9, 1.5, 1.0); capsule(arm, (hx - 1.5, 44.5), (hx - 9.2, 41.5), 1.5, 1.1, 1.0)
    img = c.raw()
    fm = fig.raw()
    img = img * (1 - fm) + fm * lit(fm, light=(-0.8, -0.4, 0.4), blur=2 * SS, base=1.0, amb=0.15) * 0.42
    am = arm.raw(); img = img * (1 - am) + am * (0.05 + 0.5 * lit(am, light=(-0.8, -0.4, 0.4), blur=1 * SS, base=1.0, amb=0.15))
    # torchlight: a soft circle that peers into each cell as we pass
    tx = 104 + 26 * np.sin(2 * np.pi * 0.21 * t)
    ty = 34 + 6 * np.sin(2 * np.pi * 0.37 * t) + bob
    find = smoothstep(9.0, 9.7, t) * (1 - smoothstep(11.6, 12.3, t))      # the torch stops on them
    tx, ty = tx + (hx - 3 - tx) * find, ty + (36 - ty) * find
    beam = np.exp(-(((GX - tx) / 30) ** 2 + ((GY - ty) / 22) ** 2))
    img = img * (0.22 + 1.7 * beam)
    # eyes in the corner, catching the light
    if look > 0:
        for ex in (-1.6, 1.6):
            e = np.exp(-(((GX - (hx - 2.6 - nod + ex)) / 0.55) ** 2 + ((GY - 26.4) / 0.4) ** 2))
            img = np.maximum(img, e * look * (0.3 + 0.7 * beam.max()))
    # the bars in front of each cell, dark against the light
    for k in range(7):
        x0 = X(k * CELL + 4)
        for b in range(10):
            bx = x0 + b * 4.6
            img = np.where((np.abs(GX - bx) < 0.6) & (GY < 62), 0.02 + 0.08 * beam, img)
        img = np.where((GY > 5) & (GY < 6.4) & (GX > x0 - 1) & (GX < x0 + 46), 0.03 + 0.1 * beam, img)
    out = downsample(np.clip(img, 0, 1), SS)
    # HELP, scratched into cell 2's wall
    tl = np.zeros((H, W), np.float32)
    draw_text(tl, "HELP", X(2 * CELL + 14), 22, v=1.0)
    for k in range(5):
        tl[34:40, int(X(2 * CELL + 14)) + k * 3:int(X(2 * CELL + 14)) + k * 3 + 1] = 1.0 if 0 <= X(2 * CELL + 14) + k * 3 < W else 0
    beam_px = np.exp(-(((np.arange(W)[None, :] - tx) / 30) ** 2 + ((np.arange(H)[:, None] - ty) / 22) ** 2))
    out = np.where(tl > 0, np.maximum(out, 0.12 + 0.55 * beam_px), out)
    # the hand: through the bars of the last cell, lunging at us
    grab = smoothstep(17.6, 18.0, t)
    if grab > 0:
        px, py = 134 - 30 * grab, 27.0                       # palm, coming at us
        hv, hm = human.grasping_hand(SS, px, py, s=0.85 + 0.85 * grab, clench=0.55 * smoothstep(18.0, 18.2, t))
        hv, hm = downsample(hv * hm * 0.72 + 0.02 * hm, SS), downsample(hm, SS)
        out = out * (1 - hm) + hv
    if t > 18.25:
        out *= 0.0 if t < 19.3 else smoothstep(19.3, 19.95, t) * 0
    out *= smoothstep(-0.1, 0.6, t) if t < 0.6 else 1
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("42_cells", frames, [DUR] * T)
