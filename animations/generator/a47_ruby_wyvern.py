"""#47 Nobody move! That's a Ruby Wyvern...
It drops into the cavern on beating wings and lands with a thud. Folds its wings. Sniffs.
The head comes round, closer, closer; its eye finds you. DON'T. MOVE. A roar that shakes the screen.
Then it's gone, back up into the dark, leaving one glinting scale on the floor."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, spline, lit, capsule, rot

T, DUR, SS = 196, 102, 3
FLOOR = 60.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
FACETS = np.abs(np.sin(GX * 1.3 + GY * 0.9) * np.sin(GX * 0.7 - GY * 1.6))      # gem-like facet pattern


def wing(c, sh, spread, flap, side=1):
    """A bat-like wing from the shoulder: arm bone, three finger bones, membrane between."""
    a = -1.9 + 1.3 * spread + 0.9 * flap
    elbow = (sh[0] + 16 * np.cos(a) * side, sh[1] + 16 * np.sin(a))
    wrist = (elbow[0] + 15 * np.cos(a + 0.6 * spread) * side, elbow[1] + 15 * np.sin(a + 0.6 * spread))
    tips = []
    for k, (L, da) in enumerate(((30, -0.5), (36, 0.15), (28, 0.8))):
        ang = a + 0.6 * spread + da * (0.3 + 0.7 * spread)
        tips.append((wrist[0] + L * spread * np.cos(ang) * side + 2 * side, wrist[1] + L * spread * np.sin(ang) + 2))
    mem = [sh, elbow, wrist] + tips + [(sh[0] + 14 * side, sh[1] + 10)]
    c.poly(mem, 0.5)
    for tp in tips:
        c.line([wrist, tp], 1.0, 0.8)
    c.line([sh, elbow, wrist], 1.0, 1.4)


def frame(f):
    t = f * DUR / 1000.0
    # where it is: dropping in, standing, leaving
    by = keyframes(t, [(0.0, -50.0), (2.6, FLOOR - 22), (14.6, FLOOR - 22), (17.0, -70.0)])
    land = np.exp(-((t - 2.7) / 0.12) ** 2)
    shake = (np.sin(t * 90) * 1.4 * (12.2 < t < 13.6) + np.sin(t * 70) * 1.0 * land)
    flying = (t < 3.4) or (t > 13.9)
    flap = np.sin(2 * np.pi * 2.0 * t) if flying else 0.0
    spread = 1.0 if flying else 0.25 + 0.75 * (1 - smoothstep(3.0, 4.2, t)) + 0.75 * smoothstep(12.2, 12.8, t) * (t < 13.6)
    spread = min(spread, 1.0)
    # the head's journey: sniffing the floor, then coming round towards us
    hx, hy = keyframes(t, [(0, (62, 18)), (3.4, (62, 18)), (4.6, (54, 40)), (5.6, (70, 44)), (6.6, (48, 42)),
                           (7.8, (84, 30)), (9.4, (100, 26)), (12.0, (100, 26)), (12.4, (96, 22)), (13.6, (96, 22)),
                           (14.4, (62, 16)), (20, (62, 16))])
    roar = smoothstep(12.2, 12.4, t) * (1 - smoothstep(13.4, 13.7, t))
    bx = 128.0
    sx, sy = shake, 0.0
    img = 0.03 + 0.04 * np.exp(-(((GX - 104) / 90) ** 2 + ((GY - 10) / 30) ** 2))            # cave gloom
    img = np.where(GY > FLOOR, 0.06 + 0.03 * np.sin(GX * 0.25), img)
    c = Canvas(SS, 0.0); wc = Canvas(SS, 0.0)
    if by > -60:
        body = (bx + sx, by)
        shoulder = (bx - 8 + sx, by - 4)
        wing(wc, (shoulder[0] + 4, shoulder[1]), spread, flap, side=1)
        # body, tail, legs
        c.poly(spline([(bx - 14 + sx, by - 2), (bx - 4 + sx, by - 9), (bx + 12 + sx, by - 6), (bx + 18 + sx, by + 2),
                       (bx + 6 + sx, by + 10), (bx - 10 + sx, by + 8)], n=6), 1.0)
        tail = [(bx + 16 + sx, by), (bx + 34 + sx, by + 6 + 2 * np.sin(t * 1.3)), (bx + 50 + sx, by + 4 + 3 * np.sin(t * 1.3 + 1)),
                (bx + 62 + sx, by - 2 + 3 * np.sin(t * 1.3 + 2))]
        pts = spline(tail, closed=False, n=6)
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            rr = 5.5 * (1 - i / len(pts)) + 0.6
            capsule(c, p0, p1, rr, rr * 0.95, 1.0)
        for lx, ph in ((bx - 2, 0.0), (bx + 8, 0.6)):
            tuck = 6 if flying else 0
            knee = (lx + 5 + sx, by + 10 - tuck * 0.5)
            foot = (lx + sx, min(by + 22 - tuck, FLOOR))
            capsule(c, (lx + sx, by + 4), knee, 4.5, 3.0, 1.0)
            capsule(c, knee, foot, 3.0, 2.0, 1.0)
            for k in (-1, 0, 1):
                capsule(c, foot, (foot[0] - 4 + k * 1.5, foot[1] + 0.5), 1.2, 0.5, 1.0)
        # the neck: a curve from shoulder to head
        hxs, hys = hx + sx, hy + sy
        neck = spline([shoulder, ((shoulder[0] + hxs) / 2 + 2, min(shoulder[1], hys) - 6), (hxs + 6, hys + 1)], closed=False, n=8)
        for i, (p0, p1) in enumerate(zip(neck, neck[1:])):
            capsule(c, p0, p1, 4.8 - 1.8 * i / len(neck), 4.6 - 1.8 * i / len(neck), 1.0)
        # head: long angular skull, horns, jaw (opens to roar)
        skull = [(hxs + 6, hys - 3), (hxs - 2, hys - 4), (hxs - 11, hys - 1), (hxs - 12, hys + 1), (hxs + 4, hys + 2)]
        c.poly(skull, 1.0)
        jaw = rot([(hxs + 4, hys + 1.5), (hxs - 10, hys + 1.5), (hxs - 9, hys + 3.5), (hxs + 4, hys + 4)], hxs + 4, hys + 1.5, -0.55 * roar)
        c.poly(jaw, 1.0)
        for k, (dx, L) in enumerate(((3, 9), (6, 7))):
            c.line([(hxs + dx, hys - 3), (hxs + dx + L, hys - 7 - 2 * k), (hxs + dx + L + 3, hys - 6 - 2 * k)], 1.0, 1.3 - 0.3 * k)
        m = np.clip(c.raw() + wc.raw() * 0, 0, 1)
        wm = wc.raw()
        shade = lit(np.clip(m, 0, 1), light=(-0.6, -0.8, 0.5), blur=2 * SS, base=1.0, amb=0.15)
        glint_phase = np.sin(GX * 0.35 - t * 3.0) * np.sin(GY * 0.5 + t * 1.7)
        ruby = 0.03 + 0.55 * shade * (0.35 + 0.65 * FACETS ** 1.5) + 0.7 * (FACETS > 0.9) * (glint_phase > 0.45) * shade
        membrane = (wm > 0.3) & (wm < 0.75)
        img = np.where(membrane, 0.1 + 0.08 * FACETS + 0.06 * np.sin(GX * 0.6 + GY * 0.2), img)
        img = np.where(wm >= 0.75, 0.32, img)
        img = img * (1 - m) + m * ruby
        # the eye: a slit of light that brightens as it finds you
        stare = 0.5 + 0.5 * smoothstep(8.6, 9.6, t) * (1 - smoothstep(14.0, 14.4, t))
        eye = np.exp(-(((GX - (hxs - 2)) / 1.4) ** 2 + ((GY - (hys - 1.6)) / 0.45) ** 2))
        img = np.maximum(img, eye * stare)
        # breath: smoke puffs from the nostrils while sniffing
        if 3.6 < t < 8.0:
            ph = (t * 1.5) % 1.0
            puff = np.exp(-(((GX - (hxs - 13 - 6 * ph)) / (1 + 3 * ph)) ** 2 + ((GY - (hys + 1 - 2 * ph)) / (1 + 2 * ph)) ** 2))
            img = np.maximum(img, puff * 0.25 * (1 - ph))
    # dust from the landing
    if 2.6 < t < 4.6:
        a = t - 2.6
        for dxd in (-1, 1):
            dust = np.exp(-(((GX - bx - dxd * (10 + 18 * a)) / (5 + 8 * a)) ** 2 + ((GY - FLOOR + 2 + 3 * a) / (2 + 2 * a)) ** 2))
            img = np.maximum(img, dust * 0.3 * (1 - a / 2))
    # the scale it leaves behind
    if t > 15.5:
        sc = np.exp(-(((GX - 132) / 1.4) ** 2 + ((GY - FLOOR + 0.5) / 0.8) ** 2))
        img = np.maximum(img, sc * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t)) * smoothstep(15.5, 16.5, t) * (1 - smoothstep(19.2, 19.9, t)))
    out = downsample(np.clip(img, 0, 1), SS)
    if 9.6 < t < 12.2:
        tl = np.zeros((H, W), np.float32)
        draw_text(tl, "DON'T. MOVE.", 26, 2, v=0.8 * smoothstep(9.6, 10.0, t))
        out = np.maximum(out, tl)
    return out


frames = [frame(f) for f in range(T)]
finish("47_ruby_wyvern", frames, [DUR] * T)
