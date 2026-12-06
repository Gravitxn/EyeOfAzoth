"""#13 There's a hole. Jumping down is the only way.
Looking down a brick shaft from its broken rim; pebbles drop into the dark. A lean. The fall.
Black. Then you're standing at the rim again."""
import numpy as np
from oled import W, H, downsample, finish, smoothstep, ease, draw_text, text_width

T, DUR, SS = 196, 102, 2
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
CX, CY = W / 2, H / 2
dx = ((gx + 0.5) / SS - CX) / 1.9          # the hole is wide and short on this screen
dy = ((gy + 0.5) / SS - CY)
r = np.sqrt(dx * dx + dy * dy) + 1e-3
ang = np.arctan2(dy, dx)
rng = np.random.default_rng(13)
# ragged rim: radius wobbles with angle
rim_r = 21 + 1.3 * np.sin(ang * 5 + 1) + 0.7 * np.sin(ang * 11 + 2) + 0.5 * np.sin(ang * 23)
pebbles = [(rng.uniform(-np.pi, np.pi), rng.uniform(0, 1), rng.uniform(0.6, 1.0)) for _ in range(6)]


def frame(f):
    t = f * DUR / 1000.0
    ending = t >= 18.2
    fade_end = smoothstep(18.2, 19.9, t) if ending else 1.0
    if ending:
        t = 0.0                                        # back at the rim, as at the start
    lean = ease(smoothstep(5.0, 7.6, t))              # 0 standing, 1 leaning over
    fall = smoothstep(7.6, 8.2, t)                     # 1 once falling
    travel = 0.0
    if t > 7.6:
        u = min(1.0, (t - 7.6) / 6.2)
        travel = 40 * u * u + 8 * u                    # accelerating
    zoom = 1 + 0.35 * lean + 2.5 * fall                # rim swells and leaves the frame as you drop
    rr = r / zoom
    # shaft walls: depth from radius, bricks from angle x depth
    depth = 26.0 / np.maximum(rr, 0.6) + travel
    course = np.floor(depth * 1.4)
    brick_u = (ang / (2 * np.pi) * 24 + 0.5 * (course % 2)) % 1.0
    mortar = (np.abs((depth * 1.4) % 1.0 - 0.5) > 0.42) | (np.abs(brick_u - 0.5) > 0.44)
    shade = np.clip(1.0 - (depth - travel) / 9.0, 0, 1) ** 1.6 * (1 - 0.35 * fall) + 0.15 * fall * np.clip(1.0 - (depth - travel) / 30.0, 0, 1)
    wall = np.where(mortar, 0.08, 0.36 + 0.06 * np.sin(course * 7.1 + brick_u * 3)) * shade * (1 - 0.45 * fall)
    # light falls off with depth: the bottom is pure black
    img = wall
    # the broken floor around the rim, until we're past it
    if fall < 1.0:
        floor = (rr > rim_r)
        grit = 0.10 + 0.05 * (np.sin(gx * 1.3 + gy * 0.7) * np.sin(gy * 2.1 - gx * 0.4) > 0.3)
        near = np.clip(1 - (rr - rim_r) / 14, 0, 1)            # torchlight on the floor near the edge
        edge = (rr > rim_r) & (rr < rim_r + 1.4)
        floor_v = np.where(edge, 0.55, grit * (0.5 + 1.4 * near)) * (1 - fall)
        img = np.where(floor, floor_v, img)
    # pebbles: knocked loose, shrinking as they fall away
    for a0, ph, b in pebbles:
        p = (t / 2.6 + ph) % 1.0
        if t > 7.0:
            continue
        rad = (rim_r.mean() - 2) * (1 - p) ** 2 * zoom
        px = CX + np.cos(a0) * rad * 1.9
        py = CY + np.sin(a0) * rad
        size = 1.2 * (1 - p) + 0.3
        img = np.maximum(img, b * (1 - p) * np.exp(-(((gx / SS - px) ** 2 + (gy / SS - py) ** 2) / (size * size))))
    # the long dark: speed streaks while falling
    if t > 8.2:
        streak = np.clip(np.sin(ang * 40 + travel * 0.3) - 0.92, 0, 1) * 6 * np.clip(rr / 30, 0, 1)
        img = np.maximum(img, streak * 0.4 * (1 - smoothstep(13.0, 13.8, t)))
    out = downsample(img, SS)
    # impact: a white flash, then black
    if 13.8 <= t < 14.0:
        out = np.ones_like(out) * 0.9
    elif t >= 14.0:
        out *= 0.0
        a = smoothstep(15.2, 15.8, t) * (1 - smoothstep(17.4, 18.0, t))
        msg = "...STILL FALLING."
        draw_text(out, msg, (W - text_width(msg)) / 2, 28, v=0.95 * a)
    out *= fade_end
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("13_hole", frames, [DUR] * T, dither=True)
