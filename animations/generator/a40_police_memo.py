"""#40 A message from the police department. I should focus...
(Survival-horror mood, original text; no real game's names or logos.)
A dot-matrix printer chatters out an internal memo, line by line, the paper feeding upward."""
import numpy as np
from oled import W, H, finish, draw_text, smoothstep

T, DUR = 196, 102
LINES = ["CITY POLICE DEPT.", "INTERNAL MEMO  09/28", "TO: ALL UNITS", "",
         "DO NOT ENGAGE ALONE.", "THEY DO NOT FEEL PAIN.", "IF BITTEN, REPORT IT.", "AIM FOR THE HEAD.", ""]
STARTS = [0.6 + i * 2.0 for i in range(len(LINES))]
CPS = 15.0
PX0, PX1 = 28, 182
PRINT_Y = 50                                     # the line being printed sits here
FEED = 9


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    # how far the paper has fed up: one line's worth after each line finishes
    fed = 0.0
    for i, (s, line) in enumerate(zip(STARTS, LINES)):
        done = s + max(len(line), 1) / CPS
        fed += FEED * smoothstep(done + 0.05, done + 0.35, t)
    paper = np.zeros((H, W), np.float32)
    paper[:, PX0:PX1] = 0.36
    yy = np.arange(H)[:, None]
    holes = ((yy + int(fed)) % 6 == 2)
    for hx in (PX0 + 3, PX1 - 4):
        paper[:, hx:hx + 2] = np.where(holes, 0.04, paper[:, hx:hx + 2])
    perf = ((yy + int(fed)) % 54 == 0) & (np.arange(W)[None, :] % 3 == 0)
    paper = np.where(perf & (paper > 0.3), 0.22, paper)
    img = paper
    head_x = None
    ink = np.zeros((H, W), np.float32)
    for i, (s, line) in enumerate(zip(STARTS, LINES)):
        if t < s:
            continue
        n = int(min(len(line), (t - s) * CPS))
        y = PRINT_Y + i * FEED - fed
        bold = i in (0, 7)
        draw_text(ink, line[:n], PX0 + 9, y, v=1.0)
        if bold:
            draw_text(ink, line[:n], PX0 + 10, y, v=1.0)
        if n < len(line):
            head_x = PX0 + 9 + n * 6
    # dotty ink: the printer's pins leave a slightly broken texture
    dots = (np.indices((H, W)).sum(axis=0) % 2 == 0) | (np.random.default_rng(f).random((H, W)) > 0.35)
    img = np.where((ink > 0) & dots, 0.04, img)
    # the print head carriage
    img[57:64, :] = 0.06
    img[57, :] = 0.15
    hx = head_x if head_x is not None else PX0 + 9
    img[55:62, int(hx) - 3:int(hx) + 4] = 0.3
    img[55, int(hx) - 3:int(hx) + 4] = 0.5
    fade = smoothstep(0.0, 0.5, t) * (1 - smoothstep(19.3, 19.95, t))
    return img * fade


frames = [frame(f) for f in range(T)]
finish("40_police_memo", frames, [DUR] * T, dither=False)
