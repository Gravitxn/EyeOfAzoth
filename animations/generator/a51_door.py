"""#51 The door. (Corridor series: survival-horror mood, original scene.)
A heavy door under a weak lamp. It creaks open onto nothing. You walk through.
Darkness. The same door again."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, ease

T, DUR, SS = 196, 102, 3
F = 62.0                       # focal length (px)
CX, CY = W / 2, H / 2 + 2
DZ = 2.3                       # the door's wall, metres ahead
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def proj(x, y, z, zc, bob):
    d = max(z - zc, 0.05)
    return (CX + F * x / d, CY - F * (y - bob) / d)


def frame(f):
    t = f * DUR / 1000.0
    open_a = np.radians(105) * ease(smoothstep(2.2, 8.4, t))
    walk = ease(smoothstep(9.6, 15.0, t))
    zc = walk * (DZ + 0.6)
    bob = 0.03 * np.sin(2 * np.pi * 1.7 * t) * (0 < walk < 1)
    lamp = 0.85 + 0.15 * np.sin(2 * np.pi * 11 * f / T) * np.sin(2 * np.pi * 5 * f / T)
    if 6.1 < t < 6.3:
        lamp = 0.25                                            # the lamp stutters as the door gives

    c = Canvas(SS, 0.0)
    P = lambda x, y, z: proj(x, y, z, zc, bob)
    if zc < DZ - 0.05:
        # wall, with faint vertical paper stripes drawn after
        c.poly([P(-6, 2, DZ), P(6, 2, DZ), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.2)
        # floor: from the camera to the wall
        c.poly([P(-6, -1.2, zc + 0.3), P(6, -1.2, zc + 0.3), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.1)
        # skirting
        c.poly([P(-6, -1.05, DZ), P(6, -1.05, DZ), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.3)
        # door frame and the dark opening
        c.poly([P(-0.65, 1.0, DZ), P(0.65, 1.0, DZ), P(0.65, -1.2, DZ), P(-0.65, -1.2, DZ)], 0.42)
        c.poly([P(-0.55, 0.92, DZ), P(0.55, 0.92, DZ), P(0.55, -1.2, DZ), P(-0.55, -1.2, DZ)], 0.0)
        # the leaf, hinged on the left, swinging away from us
        hx = -0.55
        ex = hx + 1.1 * np.cos(open_a)
        ez = DZ + 1.1 * np.sin(open_a)
        def L(u, y):          # u: 0 at the hinge, 1 at the free edge
            return P(hx + (ex - hx) * u, y, DZ + (ez - DZ) * u)
        shade = 0.36 * (0.55 + 0.45 * np.cos(open_a))           # darker as it turns from the lamp
        c.poly([L(0, 0.92), L(1, 0.92), L(1, -1.2), L(0, -1.2)], shade)
        for (u0, u1, y0, y1) in ((0.14, 0.86, 0.78, 0.0), (0.14, 0.86, -0.15, -1.02)):   # raised panels
            c.poly([L(u0, y0), L(u1, y0), L(u1, y1), L(u0, y1)], shade * 0.55)
            c.poly([L(u0, y0), L(u0 + 0.04, y0), L(u0 + 0.04, y1), L(u0, y1)], shade * 1.4)
            c.poly([L(u0 + 0.04, y0 - 0.05), L(u1 - 0.04, y0 - 0.05), L(u1 - 0.04, y0 - 0.1), L(u0 + 0.04, y0 - 0.1)], shade * 1.5)
        kx, ky = L(0.88, -0.1)
        c.ellipse(kx, ky, max(0.6, 3.2 / max(DZ - zc, 0.3)), max(0.6, 3.2 / max(DZ - zc, 0.3)), 0.8 * lamp)
        # the wall lamp above the door
        lx, ly = P(0, 1.35, DZ - 0.05)
        c.poly([P(-0.18, 1.45, DZ - 0.05), P(0.18, 1.45, DZ - 0.05), P(0.1, 1.25, DZ - 0.05), P(-0.1, 1.25, DZ - 0.05)], 0.45)
    img = c.raw()
    # lamp pool of light on the wall and door
    if zc < DZ - 0.05:
        lx, ly = P(0, 1.3, DZ)
        d = max(DZ - zc, 0.3)
        pool = np.exp(-(((GX - lx) / (110 / d)) ** 2 + ((GY - ly) / (90 / d)) ** 2))
        img = img * (0.25 + 1.3 * pool * lamp)
        stripes = (np.sin((GX - CX) * d * 1.2) > 0.6) & (img > 0.02) & (img < 0.35)
        img = np.where(stripes, img * 0.82, img)
        img = np.maximum(img, np.exp(-(((GX - lx) / 3) ** 2 + ((GY - ly - 1) / 1.2) ** 2)) * lamp)
    out = downsample(np.clip(img, 0, 1), SS)
    # through the door: darkness, then the same door fades back in
    fade = smoothstep(0.0, 1.2, t) * (1 - smoothstep(13.8, 15.0, t))
    if t > 18.4:
        fade = smoothstep(18.4, 19.95, t)
        out = downsample(np.clip(frame_static(), 0, 1), SS)
    return out * fade


_static = None
def frame_static():
    """The opening view (door shut), used for the fade back in, so the loop joins up."""
    global _static
    if _static is None:
        _static = render_at(0.0)
    return _static


def render_at(t0):
    # re-run the scene at time t0 at full resolution (without fades)
    f = int(round(t0 * 1000 / DUR))
    t_backup = t0
    c = Canvas(SS, 0.0)
    return _frame_raw(f)


def _frame_raw(f):
    # same as frame() up to the downsample, without fades; t forced to the start pose
    t = 1.5
    open_a, zc, bob, lamp = 0.0, 0.0, 0.0, 0.92
    c = Canvas(SS, 0.0)
    P = lambda x, y, z: proj(x, y, z, zc, bob)
    c.poly([P(-6, 2, DZ), P(6, 2, DZ), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.2)
    c.poly([P(-6, -1.2, zc + 0.3), P(6, -1.2, zc + 0.3), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.1)
    c.poly([P(-6, -1.05, DZ), P(6, -1.05, DZ), P(6, -1.2, DZ), P(-6, -1.2, DZ)], 0.3)
    c.poly([P(-0.65, 1.0, DZ), P(0.65, 1.0, DZ), P(0.65, -1.2, DZ), P(-0.65, -1.2, DZ)], 0.42)
    c.poly([P(-0.55, 0.92, DZ), P(0.55, 0.92, DZ), P(0.55, -1.2, DZ), P(-0.55, -1.2, DZ)], 0.0)
    hx = -0.55
    def L(u, y):
        return P(hx + 1.1 * u, y, DZ)
    shade = 0.36
    c.poly([L(0, 0.92), L(1, 0.92), L(1, -1.2), L(0, -1.2)], shade)
    for (u0, u1, y0, y1) in ((0.14, 0.86, 0.78, 0.0), (0.14, 0.86, -0.15, -1.02)):
        c.poly([L(u0, y0), L(u1, y0), L(u1, y1), L(u0, y1)], shade * 0.55)
        c.poly([L(u0, y0), L(u0 + 0.04, y0), L(u0 + 0.04, y1), L(u0, y1)], shade * 1.4)
        c.poly([L(u0 + 0.04, y0 - 0.05), L(u1 - 0.04, y0 - 0.05), L(u1 - 0.04, y0 - 0.1), L(u0 + 0.04, y0 - 0.1)], shade * 1.5)
    kx, ky = L(0.88, -0.1)
    c.ellipse(kx, ky, 1.07, 1.07, 0.8 * lamp)
    c.poly([P(-0.18, 1.45, DZ - 0.05), P(0.18, 1.45, DZ - 0.05), P(0.1, 1.25, DZ - 0.05), P(-0.1, 1.25, DZ - 0.05)], 0.45)
    img = c.raw()
    lx, ly = P(0, 1.3, DZ)
    d = DZ
    pool = np.exp(-(((GX - lx) / (110 / d)) ** 2 + ((GY - ly) / (90 / d)) ** 2))
    img = img * (0.25 + 1.3 * pool * lamp)
    stripes = (np.sin((GX - CX) * d * 1.2) > 0.6) & (img > 0.02) & (img < 0.35)
    img = np.where(stripes, img * 0.82, img)
    img = np.maximum(img, np.exp(-(((GX - lx) / 3) ** 2 + ((GY - ly - 1) / 1.2) ** 2)) * lamp)
    return img


frames = [frame(f) for f in range(T)]
finish("51_door", frames, [DUR] * T, dither=True)
