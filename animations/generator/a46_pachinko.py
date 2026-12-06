"""#46 Pachinko? That's the best you could come up with?
Steel balls rain down through a field of pins, bouncing for real (a little physics simulation).
One drops into the centre pocket: lights, JACKPOT!... a single ball rolls out. "...THAT'S IT?" """
import numpy as np
from oled import W, H, finish, draw_text, smoothstep

T, DUR = 196, 102
X0, X1 = 44.0, 164.0
POCKET = (104.0, 44.0)
r = np.random.default_rng(46)
PINS = []
for row, y in enumerate(np.arange(8, 56, 6.5)):
    off = 4.5 if row % 2 else 0.0
    for x in np.arange(X0 + 5 + off, X1 - 4, 9.0):
        if abs(x - POCKET[0]) < 5 and abs(y - POCKET[1]) < 5:
            continue
        PINS.append((x, y))
PINS = np.array(PINS)


def simulate():
    balls = []                                     # [x, y, vx, vy, alive, captured_time]
    spawn = sorted(r.uniform(0.4, 13.5, 26))
    hist, events = [], []
    dt, sub = DUR / 1000.0, 12
    h = dt / sub
    si = 0
    for f in range(T):
        t = f * dt
        while si < len(spawn) and spawn[si] <= t:
            balls.append([r.uniform(X0 + 10, X1 - 10), -2.0, r.uniform(-12, 12), 10.0, True]); si += 1
        for _ in range(sub):
            for b in balls:
                if not b[4]:
                    continue
                b[3] += 170 * h
                b[0] += b[2] * h; b[1] += b[3] * h
                d = PINS - (b[0], b[1])
                dist = np.hypot(d[:, 0], d[:, 1])
                k = np.argmin(dist)
                if dist[k] < 2.3:
                    nx, ny = -d[k] / max(dist[k], 1e-3)
                    vn = b[2] * nx + b[3] * ny
                    if vn < 0:
                        b[2] -= 1.55 * vn * nx; b[3] -= 1.55 * vn * ny
                        b[2] += r.normal(0, 3)
                    b[0], b[1] = PINS[k][0] + nx * 2.3, PINS[k][1] + ny * 2.3
                if b[0] < X0 + 1.5: b[0] = X0 + 1.5; b[2] = abs(b[2]) * 0.5
                if b[0] > X1 - 1.5: b[0] = X1 - 1.5; b[2] = -abs(b[2]) * 0.5
                if abs(b[0] - POCKET[0]) < 2.6 and abs(b[1] - POCKET[1]) < 1.5 and b[3] > 0:
                    b[4] = False; events.append(t)
                if b[1] > H + 3:
                    b[4] = False
        hist.append([(b[0], b[1]) for b in balls if b[4]])
    return hist, events


HIST, WINS = simulate()
WIN = min(WINS, key=lambda w: abs(w - 9.0)) if WINS else 9.0


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    img[:, int(X0) - 2:int(X0)] = 0.25; img[:, int(X1):int(X1) + 2] = 0.25
    img[:, int(X0):int(X1)] = 0.04
    for x, y in PINS:
        img[int(y), int(x)] = 0.45
    # the centre pocket ("tulip")
    px, py = int(POCKET[0]), int(POCKET[1])
    img[py + 1, px - 3:px + 4] = 0.5; img[py - 2:py + 2, px - 3] = 0.5; img[py - 2:py + 2, px + 3] = 0.5
    win = smoothstep(WIN, WIN + 0.1, t) * (1 - smoothstep(WIN + 3.2, WIN + 3.4, t))
    # side lamps: lazy chase, frantic during the win
    for k in range(8):
        y = 4 + k * 8
        on = ((k + f // 4) % 4 == 0) if win == 0 else ((k + f) % 2 == 0)
        for x in (int(X0) - 10, int(X1) + 8):
            img[y:y + 3, x:x + 3] = 0.85 if on else 0.12
    yy, xx = np.mgrid[0:H, 0:W]
    for x, y in HIST[f]:
        d = np.hypot(xx - x, yy - y)
        img = np.maximum(img, np.clip(2.1 - d, 0, 1) * (0.65 + 0.35 * np.exp(-((xx - x + 0.6) ** 2 + (yy - y + 0.6) ** 2) / 0.4)))
    tl = np.zeros((H, W), np.float32)
    if win > 0 and (f // 2) % 2 == 0:
        draw_text(tl, "JACKPOT!", 104 - 24, 1, v=1.0)
    if WIN + 3.4 < t < WIN + 7.5:
        draw_text(tl, "...THAT'S IT?", 104 - 39, 57, v=0.9 * (1 - smoothstep(WIN + 7.0, WIN + 7.5, t)))
        # the prize: one ball trickles out of the bottom of the pocket
        u = smoothstep(WIN + 3.5, WIN + 5.0, t)
        by = POCKET[1] + 3 + u * 16
        img = np.maximum(img, np.clip(2.1 - np.hypot(xx - POCKET[0], yy - by), 0, 1) * 0.8 * (by < H))
    img = np.where(tl > 0, np.maximum(img, tl), img)
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("46_pachinko", frames, [DUR] * T)
print("win at", WIN, "all wins", [round(w, 1) for w in WINS])
