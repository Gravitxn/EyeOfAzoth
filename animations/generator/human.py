"""One human body, shared by every scene. Proportions are the usual figure-drawing ones: about
7.5 heads tall, hips just above halfway, fingertips at mid-thigh. Two views: side() and front().

Angles are in radians. For a limb, 0 hangs straight down and positive swings forward (side view)
or outward (front view). Everything is drawn on a Canvas as one silhouette; shade it with lit()."""
import numpy as np
from oled import capsule, spline


def _dir(a):
    return np.array([np.sin(a), np.cos(a)])                     # 0 = down, positive = towards +x


def leg_cycle(p):
    """(thigh angle, knee bend) for walking phase p: the knee folds as the leg swings through."""
    return 0.40 * np.sin(p) + 0.05, 0.10 + 0.72 * max(0.0, np.cos(p)) ** 1.6 + 0.12 * max(0.0, -np.cos(p))


def side(c, x, foot_y, h, phase=None, facing=1, lean=0.04, arms=None, nod=0.0, coat=False, v=1.0):
    """Side view, h px tall. phase=None stands still. arms: ((shoulder, elbow), (shoulder, elbow)) or None.
    Returns a dict of screen positions."""
    M = lambda q: (float(x + facing * q[0] * h), float(foot_y + (q[1] - low) * h))
    legs, low = [], 0.0
    for off in (0.0, np.pi):
        a, k = leg_cycle(phase + off) if phase is not None else ((0.07, 0.04) if off == 0 else (-0.07, 0.02))
        knee = _dir(a) * 0.245
        ankle = knee + _dir(a - k) * 0.235
        tilt = 0.0 if phase is None else 0.55 * max(0.0, -np.sin(phase + off)) * max(0.0, np.cos(phase + off)) * 1.6
        toe = ankle + np.array([np.cos(tilt) * 0.105, 0.022 + np.sin(tilt) * 0.10])
        legs.append((knee, ankle, toe)); low = max(low, ankle[1] + 0.03, toe[1] + 0.012)
    r = lambda k: k * h
    for knee, ankle, toe in legs:
        capsule(c, M((0, 0.0)), M(knee), r(.052), r(.036), v)
        capsule(c, M(knee), M(ankle), r(.036), r(.020), v)
        capsule(c, M(ankle + np.array([-.018, .012])), M(toe), r(.020), r(.013), v)
    up = np.array([np.sin(lean), -np.cos(lean)]); fw = np.array([np.cos(lean), np.sin(lean)])
    B = lambda f, u: M(fw * f + up * u)
    back = [(-.055, -.03), (-.062, .03), (-.040, .11), (-.058, .22), (-.045, .30)]
    front = [(.020, .325), (.062, .24), (.050, .14), (.048, .05), (.050, -.03)]
    c.poly(spline([B(*q) for q in back + front], n=6), v)
    if coat:
        s = 0.0 if phase is None else 0.02 * np.sin(phase * 2)
        c.poly(spline([B(-.060, .28), B(-.070, .05), M((-.095 - s, .24)), M((.075 + s, .24)), B(.062, .05), B(.066, .27)], n=6), v)
    sh = fw * -.004 + up * .285
    if arms is None:
        q = np.sin(phase) if phase is not None else 0.0
        arms = ((-.36 * q, .22 + .20 * max(0, -q)), (.36 * q, .22 + .20 * max(0, q)))
    hands = []
    for a, e in arms:
        el = sh + _dir(a + lean * 0) * .175; wr = el + _dir(a + e) * .145; hd = wr + _dir(a + e + .15) * .045
        capsule(c, M(sh), M(el), r(.034), r(.026), v); capsule(c, M(el), M(wr), r(.026), r(.017), v)
        capsule(c, M(wr), M(hd), r(.019), r(.013), v); hands.append(M(hd))
    neck = up * .325 + fw * .008
    skull = neck + up * .085 + fw * .018
    capsule(c, M(neck - up * .02), M(skull - up * .03), r(.030), r(.028), v)
    ca, sa = np.cos(nod), np.sin(nod)
    prof = [(-.052, -.005), (-.040, .045), (.004, .062), (.044, .042), (.052, .012), (.064, -.010), (.053, -.018),
            (.052, -.040), (.034, -.060), (.004, -.040), (-.030, -.038)]                     # brow, nose, chin, nape
    c.poly(spline([M(skull + fw * (a * ca + b * sa) + up * (b * ca - a * sa)) for a, b in prof], n=5), v)
    return dict(head=M(skull), hands=hands, hip=M((0, 0)), shoulder=M(sh))


def front(c, x, foot_y, h, phase=None, sway=1.0, arms=None, tilt=0.0, droop=0.0, coat=False, v=1.0):
    """Front (or back) view, h px tall, walking towards us if phase is given. arms: ((out, elbow, reach), same) for
    screen-left and screen-right; reach 0..1 foreshortens the forearm. droop: one shoulder lower. Returns positions."""
    s = np.sin(phase) if phase is not None else 0.0
    dx = 0.018 * s * sway
    M = lambda a, b: (float(x + a * h), float(foot_y + b * h))
    r = lambda k: k * h
    for side_ in (-1, 1):
        lift = max(0.0, side_ * (np.cos(phase) if phase is not None else 0.0))
        hx, kx, ax = side_ * .048 + dx, side_ * (.056 + .010 * lift) + dx * .6, side_ * .052
        ky, ay = -.27 - .035 * lift, -.035 - .060 * lift
        capsule(c, M(hx, -.50), M(kx, ky), r(.055), r(.037), v); capsule(c, M(kx, ky), M(ax, ay), r(.038), r(.022), v)
        c.poly([M(ax - .024, ay - .01), M(ax + .024, ay - .01), M(ax + side_ * .012 + .030, ay + .035), M(ax + side_ * .012 - .030, ay + .035)], v)
    sl, sr = -.795 + droop * .5, -.795 - droop * .5                       # shoulder heights
    d2 = -dx * .6
    c.poly(spline([M(-.085 + dx, -.47), M(-.078 + dx, -.56), M(-.066, -.64), M(-.090 + d2, -.73), M(-.112 + d2, sl + .012), M(-.085 + d2, sl - .018), M(-.036 + d2, -.845),
                   M(.036 + d2, -.845), M(.085 + d2, sr - .018), M(.112 + d2, sr + .012), M(.090 + d2, -.73), M(.066, -.64), M(.078 + dx, -.56), M(.085 + dx, -.47)], n=6), v)
    if coat:
        c.poly(spline([M(-.115 + d2, -.76), M(-.085, -.60), M(-.100 + dx, -.27), M(.100 + dx, -.27), M(.085, -.60), M(.115 + d2, -.76)], n=6), v)
    if arms is None:
        arms = ((.10, .02, .25 * max(0, s)), (.10, .02, .25 * max(0, -s)))
    hands = []
    for side_, y0, (a, e, reach) in zip((-1, 1), (sl, sr), arms):
        S = np.array([side_ * .118 + d2, y0 + .022])
        D = lambda q: np.array([side_ * np.sin(q), np.cos(q)])
        el = S + D(a) * .172; wr = el + D(a + e) * .150 * (1 - .6 * reach); hd = wr + D(a + e) * .048
        capsule(c, M(*S), M(*el), r(.034), r(.026), v); capsule(c, M(*el), M(*wr), r(.026 + .010 * reach), r(.018 + .012 * reach), v)
        capsule(c, M(*wr), M(*hd), r(.021 + .010 * reach), r(.014 + .008 * reach), v); hands.append(M(*hd))
    nx = d2 + .5 * tilt * .05
    capsule(c, M(d2, -.80), M(nx + tilt * .03, -.875), r(.034), r(.030), v)
    ct, st = np.cos(tilt), np.sin(tilt); hc = (nx + tilt * .06, -.932)
    head = [(0, -.068), (.036, -.056), (.050, -.018), (.046, .020), (.028, .054), (0, .066), (-.028, .054), (-.046, .020), (-.050, -.018), (-.036, -.056)]
    c.poly(spline([M(hc[0] + a * ct - b * st, hc[1] + a * st + b * ct) for a, b in head], n=5), v)
    return dict(head=M(*hc), hands=hands, scale=h)
