"""#33 The back of the server rack flickers with life. Don't. Touch. Anything.
Blinking activity lights, spinning fans, cables drooping in the fan wind, a sticky note.
Then one cable slips loose. Everything panics, goes dark... and boots back up, one row at a time."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, spline, rot

T, DUR, SS = 196, 102, 3
ROWS = [3 + i * 9.5 for i in range(6)]
X0, X1 = 30.0, 178.0
SLIP = 11.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def row_power(i, t):
    """0 when dark after the slip, back on during the reboot sweep."""
    off = smoothstep(13.2, 13.4, t)
    back = smoothstep(15.0 + i * 0.5, 15.2 + i * 0.5, t)
    return 1 - off + off * back


def frame(f):
    t = f * DUR / 1000.0
    c = Canvas(SS, 0.0)
    c.rect(X0 - 4, 0, X0 - 1, 64, 0.14); c.rect(X1 + 1, 0, X1 + 4, 64, 0.14)           # rack rails
    for i, y in enumerate(ROWS):
        c.rect(X0, y, X1, y + 8, 0.07)
        c.rect(X0, y, X1, y + 0.8, 0.13)
        for k in range(8):                                                         # ports
            c.rect(X0 + 40 + k * 7, y + 2.5, X0 + 45 + k * 7, y + 6, 0.2)
    img = c.raw()
    # fans
    for i, y in enumerate(ROWS):
        p = row_power(i, t)
        fc = Canvas(SS, 0.0)
        for fxc in (X0 + 8, X0 + 21):
            fc.ellipse(fxc, y + 4, 3.6, 3.6, 0.04)
            ang = 2 * np.pi * (2.3 + 0.2 * i) * t * p + i
            for b in range(5):
                bl = rot([(fxc, y + 4), (fxc + 3.2, y + 3.2), (fxc + 3.2, y + 4.8)], fxc, y + 4, ang + b * 2 * np.pi / 5)
                fc.poly(bl, 0.22)
        fm = fc.raw()
        img = np.where(fm > 0, fm, img)
    # cables: from the ports, drooping to the right-hand cable tray, swaying in the fan wind
    cc = Canvas(SS, 0.0)
    for i, y in enumerate(ROWS):
        for k in range(0, 8, 2):
            x = X0 + 42.5 + k * 7
            sway = 1.2 * np.sin(2 * np.pi * 0.7 * t + i + k) * row_power(i, t)
            loose = (i == 3 and k == 4)
            if loose and t > SLIP:
                drop = smoothstep(SLIP, SLIP + 0.6, t) * (1 - smoothstep(17.5, 18.5, t))     # plugged back in at the end
                pts = [(x + 6 * drop, y + 5 + 10 * drop), (x + 15, y + 15 + 4 * drop + sway), (X1 - 10, y + 12), (X1 - 2, min(y + 16, 63))]
            else:
                pts = [(x, y + 5), (x + 8, y + 9 + sway), (X1 - 14 + k, y + 10 + sway * 0.5), (X1 - 3, min(y + 16, 63))]
            cc.line(spline(pts, closed=False, n=6), 1.0, 1.1)
    cm = cc.raw()
    img = np.where(cm > 0.4, 0.33 + 0.08 * np.sin(GX * 2 + GY), img)
    out = downsample(np.clip(img, 0, 1), SS)
    # activity lights: random blinking; frantic when the cable slips
    r = np.random.default_rng(f // 1)
    panic = smoothstep(SLIP, SLIP + 0.2, t) * (1 - smoothstep(13.2, 13.4, t))
    for i, y in enumerate(ROWS):
        p = row_power(i, t)
        for k in range(8):
            x = int(X0 + 41 + k * 7); yy = int(y + 1.6)
            on = r.random() < (0.35 + 0.6 * panic) and p > 0.5
            if panic > 0.5:
                on = (f // 2) % 2 == 0
            out[yy, x:x + 2] = 0.95 if on else 0.12 * p
        out[int(y + 4), int(X1 - 6)] = 0.8 * p if (i + f // 8) % 3 else 0.2 * p           # power light
    # the sticky note
    note = np.zeros((H, W), np.float32)
    nx_, ny_ = 140, 50
    out[ny_:ny_ + 12, nx_:nx_ + 34] = 0.52
    draw_text(note, "DON'T", nx_ + 2, ny_ + 2, v=1.0)
    out = np.where(note > 0, 0.08, out)
    if 11.4 < t < 13.2 and (f // 2) % 2:
        draw_text(out, "!", nx_ - 6, ny_ + 2, v=0.95)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("33_server_rack", frames, [DUR] * T)
