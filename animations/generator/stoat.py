"""The stoat: a reusable little character for #18 and #43.

draw_stoat(...) returns (value, mask) at supersampled resolution. The body is a chain of
discs along a bendy spine, so it can run (arched, bounding) or stand up on its hind legs."""
import numpy as np
from oled import Canvas, lit, capsule


def _spine(a, arch, n=9, length=15.0):
    """Points from the hips (s=0) to the neck (s=1) in local coords, facing right."""
    d = np.array([np.cos(a), -np.sin(a)])          # screen direction of the body
    nrm = np.array([-np.sin(a), -np.cos(a)])        # towards the back
    return [s * length * d + arch * 3.2 * np.sin(np.pi * s) * nrm for s in np.linspace(0, 1, n)], d, nrm


def draw_stoat(ss, w, h, x, y, a=0.0, facing=1, arch=0.3, head=0.0, gait=0.0, tail_lift=0.2,
               sniff=0.0, blink=False, scale=1.0, light=(-0.5, -0.75, 0.5)):
    """x, y: the hips' ground point. a: body angle (0 = level, pi/2 = standing up).
    head: head angle in radians (0 = looking along +x). gait: running phase (radians), or None."""
    S = scale
    body = Canvas(ss, 0.0)
    belly = Canvas(ss, 0.0)
    dark = Canvas(ss, 0.0)
    eye = Canvas(ss, 0.0)
    pts, d, nrm = _spine(a, arch, length=15 * S)
    hips = np.array([x, y - 3.4 * S])

    def M(p):                                        # local -> screen, mirrored if facing left
        p = hips + np.asarray(p)
        return (float(x - (p[0] - x)) if facing < 0 else float(p[0]), float(p[1]))

    radii = np.interp(np.linspace(0, 1, len(pts)), [0, 0.3, 0.7, 1.0], [3.0, 2.8, 3.1, 2.3]) * S
    for p, r in zip(pts, radii):
        X, Y = M(p)
        body.ellipse(X, Y, r, r, 1.0)
        bp = p - nrm * r * 0.55
        bx, by = M(bp)
        belly.ellipse(bx, by, r * 0.6, r * 0.6, 1.0)
    for p0, p1, r0, r1 in zip(pts, pts[1:], radii, radii[1:]):
        capsule(body, M(p0), M(p1), r0, r1, 1.0)
    neck = pts[-1]
    hd = np.array([np.cos(head), -np.sin(head)])
    hn = np.array([-np.sin(head), -np.cos(head)])
    hc = neck + hd * 3.0 * S + nrm * 0.6 * S
    snout = hc + hd * (3.4 + 0.25 * np.sin(sniff)) * S
    capsule(body, M(neck), M(hc), 2.4 * S, 2.6 * S, 1.0)
    capsule(body, M(hc), M(snout), 2.6 * S, 1.0 * S, 1.0)
    capsule(belly, M(hc - hn * 1.2 * S), M(snout - hn * 0.4 * S), 1.3 * S, 0.6 * S, 1.0)   # pale chin and throat
    ear = hc - hd * 1.2 * S + hn * 2.4 * S
    body.ellipse(*M(ear), 1.1 * S, 1.1 * S, 1.0)
    nx, ny = M(snout + hd * 0.3 * S)
    dark.ellipse(nx, ny, 0.7 * S, 0.7 * S, 1.0)
    ex, ey = M(hc + hd * 1.0 * S + hn * 0.8 * S)
    if blink:
        eye.rect(ex - 0.9 * S, ey - 0.1, ex + 0.9 * S, ey + 0.4, 1.0)
    else:
        eye.ellipse(ex, ey, 0.85 * S, 0.85 * S, 1.0)
    # tail: from the hips backwards, curving up, black tip
    tb = pts[0]
    tdir = np.array([-np.cos(tail_lift), -np.sin(tail_lift)])      # backwards, lifted by tail_lift
    up = np.array([0.0, -1.0])
    tm = tb + tdir * 6 * S
    tt = tm + (tdir * 0.8 + up * 0.6) * 5.0 * S
    capsule(body, M(tb), M(tm), 1.5 * S, 1.3 * S, 1.0)
    tip0 = tm + (tt - tm) * 0.35
    capsule(body, M(tm), M(tip0), 1.3 * S, 1.3 * S, 1.0)
    capsule(dark, M(tip0), M(tt), 1.35 * S, 1.1 * S, 1.0)
    # legs
    ground = lambda px: np.array([px, 3.4 * S])                 # local ground line under the hips
    if gait is not None:
        sw = np.sin(gait)
        back_foot = ground(-1.5 * S + 3.5 * S * sw)
        front_foot = np.array(pts[-2]) * [1, 0] + ground(1.0 * S - 3.5 * S * sw)
        front_foot[1] = 3.4 * S
        capsule(body, M(pts[0] + d * 0.5), M(back_foot), 2.0 * S, 0.9 * S, 1.0)
        capsule(body, M(pts[-2]), M(front_foot), 1.4 * S, 0.8 * S, 1.0)
    else:                                                     # standing: haunches down, paws tucked
        capsule(body, M(pts[0]), M(ground(2.2 * S)), 2.4 * S, 1.0 * S, 1.0)
        paw = pts[-2] + (-nrm) * 2.6 * S + d * -1.2 * S
        capsule(body, M(pts[-2] - nrm * 1.2 * S), M(paw), 1.0 * S, 0.8 * S, 1.0)
    m = np.clip(body.raw() + dark.raw(), 0, 1)
    shade = lit(m, light=light if facing > 0 else (-light[0], light[1], light[2]), blur=1.6 * ss, base=1.0, amb=0.3)
    v = shade * 0.62
    v = np.where(belly.raw() > 0.5, np.maximum(v, m * (0.62 + 0.3 * shade)), v)
    v = np.where(dark.raw() > 0.5, 0.16, v)
    v = np.where(eye.raw() > 0.5, 0.0, v)
    if not blink:
        gx_, gy_ = ex + (0.35 if facing > 0 else -0.35) * S, ey - 0.35 * S
        g = Canvas(ss, 0.0); g.ellipse(gx_, gy_, 0.32 * S, 0.32 * S, 1.0)
        v = np.maximum(v, g.raw() * 0.95)
    return np.clip(v, 0, 1), m
