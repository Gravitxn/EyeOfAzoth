"""#35 A crow tilts and darts its head, measuring my confidence.
On a bare branch against a grey sky. Head held still, then snapped to a new angle (the way
birds really move), a sideways hop, a caw, a long sideways look with one bright eye."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, spline, lit, capsule, rot

T, DUR, SS = 196, 102, 4
BRANCH_Y = 55.0
S = 1.9                                  # crow size
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
# head holds: (time, tilt radians, forward offset px); snaps of ~0.07 s between them
HOLDS = [(0.0, 0.0, 0), (1.4, -0.35, 0), (2.6, 0.45, 1), (3.7, 0.0, 0), (5.6, 0.1, 2), (8.2, -0.5, 1), (9.6, 0.3, 0),
         (11.0, 0.55, 2.5), (14.2, 0.0, 0), (16.4, -0.25, 0), (18.6, 0.0, 0)]
CAWS = [6.2, 16.9]


class Scaled(Canvas):
    """A Canvas that scales everything about an anchor point (the crow's feet)."""
    def __init__(self, ss, anchor):
        super().__init__(ss, 0.0); self.a = anchor

    def _t(self, pts):
        ax, ay = self.a
        return [(ax + (x - ax) * S, ay + (y - ay) * S) for x, y in pts]

    def poly(self, pts, v):
        super().poly(self._t(pts), v)

    def ellipse(self, cx, cy, rx, ry, v):
        (x, y), = self._t([(cx, cy)])
        super().ellipse(x, y, rx * S, ry * S, v)


def head_pose(t):
    cur = HOLDS[0]
    for k, h in enumerate(HOLDS):
        if t >= h[0]:
            cur = h; prev = HOLDS[k - 1] if k else h
    u = smoothstep(cur[0], cur[0] + 0.07, t)
    return prev[1] + (cur[1] - prev[1]) * u, prev[2] + (cur[2] - prev[2]) * u


def frame(f):
    t = f * DUR / 1000.0
    sky = 0.16 + 0.2 * (1 - GY / H) + 0.06 * np.sin(GX * 0.03 + 0.4 * np.sin(GY * 0.1))
    img = sky.copy()
    # the branch, entering from the left with a twig
    bc = Canvas(SS, 0.0)
    bc.poly(spline([(0, BRANCH_Y - 1.6), (60, BRANCH_Y - 1.2), (130, BRANCH_Y - 0.4), (175, BRANCH_Y + 1.5),
                    (175, BRANCH_Y + 2.6), (130, BRANCH_Y + 2.2), (60, BRANCH_Y + 2.8), (0, BRANCH_Y + 3.2)], n=6), 1.0)
    bc.line([(160, BRANCH_Y + 0.5), (172, BRANCH_Y - 8), (178, BRANCH_Y - 15)], 1.0, 1.0)
    bm = bc.raw()
    img = np.where(bm > 0.5, 0.05, img)
    # body position: a sideways hop out and back
    hop = 0.0
    x = 110.0
    for t0, dx in ((4.6, 14.0), (18.0, -14.0)):
        u = smoothstep(t0, t0 + 0.35, t)
        x += dx * u
        if t0 < t < t0 + 0.35:
            hop = np.sin(np.pi * (t - t0) / 0.35) * 5
    if t < 4.6:
        x = 110.0
    caw = max([np.exp(-((t - c) / 0.18) ** 2) for c in CAWS])
    lean = 0.35 + 0.25 * caw + 0.15 * smoothstep(11.0, 11.4, t) * (1 - smoothstep(14.0, 14.3, t))
    fy = BRANCH_Y - hop
    tilt, fwd = head_pose(t)
    c = Scaled(SS, (x, fy))
    hip = (x, fy - 6)
    chest = (x - 7 * np.cos(lean), fy - 6 - 7 * np.sin(lean) - 3)
    c.poly(spline([(hip[0] + 5, hip[1] + 1), hip, (hip[0] - 3, hip[1] + 3), (chest[0] - 2, chest[1] + 4), (chest[0] - 4, chest[1]),
                   (chest[0] - 1, chest[1] - 4), (chest[0] + 6, chest[1] - 3), (hip[0] + 7, hip[1] - 4)], n=8), 1.0)
    c.poly([(hip[0] + 4, hip[1] - 3), (hip[0] + 19, hip[1] + 4), (hip[0] + 18, hip[1] + 6.5), (hip[0] + 3, hip[1] + 2)], 1.0)   # tail
    neck = (chest[0] - 1 - fwd, chest[1] - 3)
    hc = (neck[0] - 1.5, neck[1] - 3.2)
    head_pts = rot([(hc[0] - 3.6, hc[1]), (hc[0], hc[1] - 3.4), (hc[0] + 3.5, hc[1] - 0.5), (hc[0] + 2.4, hc[1] + 3.2),
                    (hc[0] - 2.4, hc[1] + 3.2)], neck[0], neck[1], tilt)
    c.poly(spline(head_pts, n=6), 1.0)
    capsule(c, neck, (neck[0] + 3, neck[1] + 5), 3.2, 3.6, 1.0)
    # beak (opens when it caws)
    gape = 0.55 * caw
    tip = (hc[0] - 9.0, hc[1] + 0.6)
    up = rot([(hc[0] - 2.6, hc[1] - 1.3), tip, (hc[0] - 2.6, hc[1] + 0.6)], hc[0] - 2.6, hc[1], tilt - gape / 2)
    lo = rot([(hc[0] - 2.6, hc[1] + 0.6), (tip[0] + 1, tip[1] + 0.6), (hc[0] - 2.6, hc[1] + 1.8)], hc[0] - 2.6, hc[1], tilt + gape / 2)
    up = rot(up, neck[0], neck[1], 0); lo = rot(lo, neck[0], neck[1], 0)
    up = rot(up, neck[0], neck[1], tilt); lo = rot(lo, neck[0], neck[1], tilt)
    c.poly(up, 1.0); c.poly(lo, 1.0)
    # legs gripping the branch
    capsule(c, (hip[0] - 1, hip[1] + 4), (x - 2, fy - 0.5), 0.9, 0.7, 1.0)
    capsule(c, (hip[0] + 1.5, hip[1] + 4), (x + 1.5, fy - 0.5), 0.9, 0.7, 1.0)
    m = c.raw()
    sheen = lit(m, light=(-0.4, -0.85, 0.4), blur=2.4 * SS, base=1.0, amb=0.1)
    crow = 0.02 + 0.3 * sheen ** 1.6 + 0.06 * (np.sin(GX * 3 + GY * 2) > 0.6) * sheen       # glossy black, feather texture
    img = img * (1 - m) + m * crow
    # the eye: a bright bead, closed by a pale blink now and then
    ex, ey = rot([(hc[0] - 0.6, hc[1] - 0.6)], neck[0], neck[1], tilt)[0]
    ex, ey = x + (ex - x) * S, fy + (ey - fy) * S
    blink = any(abs(t - b) < 0.09 for b in (2.0, 9.0, 13.1))
    eye = np.exp(-(((GX - ex) / 1.2) ** 2 + ((GY - ey) / 1.2) ** 2))
    stare = 1 + 0.4 * smoothstep(11.0, 11.6, t) * (1 - smoothstep(13.8, 14.2, t))
    img = np.where(eye > 0.5, 0.35 if blink else min(1.0, 0.75 * stare), img)
    return downsample(np.clip(img, 0, 1), SS)


frames = [frame(f) for f in range(T)]
finish("35_crow", frames, [DUR] * T)
