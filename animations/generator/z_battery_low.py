"""SYSTEM: low battery warning. Shown instead of the day's animation when the keyboard
reports < 10% and isn't charging. Deliberately tiny (12 frames) so it uploads in seconds."""
import numpy as np
from oled import W, H, Canvas, finish, draw_text, spline

N, DUR = 12, 150     # 1.8 s loop
frames = []
for f in range(N):
    on = f % 4 < 2                       # bar + bolt blink at ~3 Hz
    shiver = [0, 1, 0, -1][f % 4] * 0.5  # it's cold and nearly empty
    c = Canvas(3, 0.0)
    x0, y0, x1, y1 = 28 + shiver, 16, 68 + shiver, 48
    def rrect(a, b, c_, d, r, v):
        c.poly([(a + r, b), (c_ - r, b), (c_, b + r), (c_, d - r), (c_ - r, d), (a + r, d), (a, d - r), (a, b + r)], v)
    rrect(x0, y0, x1, y1, 3.0, 1.0)            # outline
    rrect(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5, 1.5, 0.0)
    rrect(x1 - 0.5, 26, x1 + 4, 38, 1.2, 1.0)  # nub
    if on:
        c.rect(x0 + 5, y0 + 5, x0 + 10, y1 - 5, 0.95)                             # the last sliver
    else:
        bolt = [(51, 20), (42, 33), (48, 33), (45, 44), (55, 30), (49, 30), (53, 20)]
        c.poly([(x + shiver, y) for x, y in bolt], 0.9)
    img = c.array()
    draw_text(img, "BATTERY", 82, 12, v=1.0, scale=2)
    draw_text(img, "UNDER 10%", 82, 32, v=0.85)
    if f < 8:
        draw_text(img, "CHARGE ME", 82, 44, v=0.95)
    frames.append(img)

finish("zz_battery_low", frames, [DUR] * N, dither=False)
