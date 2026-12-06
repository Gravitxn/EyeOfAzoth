"""#54 Fixed camera. (Corridor series: survival-horror mood, original scene.)
A high, fixed camera angle down a long hallway under a buzzing strip light. Far away, something
shambles towards us, dragging one foot. Closer. Closer. It looks up, right into the lens. Cut.
The hallway again: empty."""
import numpy as np
from oled import W, H, Canvas, downsample, finish, smoothstep, keyframes, spline, lit, capsule

T, DUR, SS = 196, 102, 3
VX, VY = 132.0, 20.0                       # vanishing point (camera looks down and a little to the right)
F = 46.0
CAMH, HALFW = 2.2, 1.6                    # camera height, half-width of the hall (metres)
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS


def P(x, y, z):
    """World (x right, y up from floor, z ahead) to screen."""
    return (VX + F * (x - 0.3) / z, VY + F * (CAMH - y) / z + 8)


def hall(light):
    """Floor, walls and ceiling drawn as depth slices, lit by strip lights at intervals."""
    c = Canvas(SS, 0.0)
    zs = np.linspace(16.0, 0.9, 60)
    lights = (2.5, 5.0, 7.5, 10.0, 12.5)
    for z0, z1 in zip(zs, zs[1:]):
        zm = (z0 + z1) / 2
        near = min(1.0, 2.5 / zm)
        glow = sum(np.exp(-((zm - lz) / 0.9) ** 2) for lz in lights)
        v = (0.03 + 0.05 * near + 0.1 * glow * near) * (0.35 + 0.65 * light)
        c.poly([P(-HALFW, 0, z0), P(HALFW, 0, z0), P(HALFW, 0, z1), P(-HALFW, 0, z1)], v * 1.2)          # floor
        c.poly([P(-HALFW, 0, z0), P(-HALFW, 2.8, z0), P(-HALFW, 2.8, z1), P(-HALFW, 0, z1)], v * 0.9)    # left wall
        c.poly([P(HALFW, 0, z0), P(HALFW, 2.8, z0), P(HALFW, 2.8, z1), P(HALFW, 0, z1)], v * 0.7)        # right wall
        c.poly([P(-HALFW, 2.8, z0), P(HALFW, 2.8, z0), P(HALFW, 2.8, z1), P(-HALFW, 2.8, z1)], v * 0.5)  # ceiling
    c.poly([P(-HALFW, 0, 16), P(HALFW, 0, 16), P(HALFW, 2.8, 16), P(-HALFW, 2.8, 16)], 0.01)            # darkness at the end
    for z0 in (3.0, 5.5, 8.0, 11.0):                                                                   # doors
        for side, v in ((-1, 0.025), (1, 0.02)):
            c.poly([P(side * HALFW, 0, z0), P(side * HALFW, 0, z0 + 0.9), P(side * HALFW, 2.1, z0 + 0.9), P(side * HALFW, 2.1, z0)], v)
    for lz in lights:                                                                                  # the strip lights
        c.poly([P(-0.12, 2.79, lz), P(0.12, 2.79, lz), P(0.12, 2.79, lz + 1.0), P(-0.12, 2.79, lz + 1.0)], 0.85 * light)
    return c.raw()


def shambler(c, z, phase, look):
    """A hunched figure; z = distance. Drags its right foot (asymmetric gait)."""
    fx, fy = P(0.0, 0.0, z)
    s = F / z * 0.62                                       # pixels per 'figure unit'
    sway = 0.25 * np.sin(phase)
    hip = (fx + sway * s, fy - 2.0 * s)
    lstep = np.sin(phase)
    capsule(c, hip, (fx - 0.3 * s + 0.6 * lstep * s, fy), 0.22 * s, 0.16 * s, 1.0)          # good leg
    capsule(c, hip, (fx + 0.35 * s - 0.15 * lstep * s, fy), 0.22 * s, 0.16 * s, 1.0)        # dragged leg
    chest = (hip[0] + 0.1 * s + 0.3 * sway * s, hip[1] - 1.5 * s)
    capsule(c, hip, chest, 0.42 * s, 0.5 * s, 1.0)
    head = (chest[0] + 0.25 * s * (1 - look), chest[1] - 0.5 * s - 0.25 * look * s)
    c.ellipse(head[0], head[1], 0.33 * s, 0.38 * s, 1.0)
    for side in (-1, 1):                                   # arms hanging, swinging loosely
        sw = 0.3 * np.sin(phase + (0 if side > 0 else np.pi))
        capsule(c, (chest[0] + side * 0.4 * s, chest[1] + 0.1 * s), (chest[0] + side * 0.5 * s + sw * s, chest[1] + 1.6 * s), 0.13 * s, 0.11 * s, 1.0)
    return head, s


def frame(f):
    t = f * DUR / 1000.0
    buzz = 1.0
    if (int(t * 10) * 7919) % 23 == 0:
        buzz = 0.45                                        # the strip light stutters
    cut = 16.5 < t < 17.0
    light = 0.0 if cut else buzz * (smoothstep(17.0, 17.6, t) if t > 17 else 1.0)
    img = hall(light)
    if t < 16.5:
        z = keyframes(t, [(0.0, 15.0), (1.0, 15.0), (15.4, 2.3), (16.5, 2.3)])
        phase = 2 * np.pi * 0.7 * t * (t < 15.4)
        look = smoothstep(15.2, 16.0, t)
        c = Canvas(SS, 0.0)
        head, s = shambler(c, z, phase, look)
        m = c.raw()
        v = 0.02 + 0.32 * lit(m, light=(0.0, -1.0, 0.3), blur=1.2 * SS, base=1.0, amb=0.15) * light
        img = img * (1 - m) + m * v
        if look > 0.3:                                     # two dull points of light where its eyes should be
            for ex in (-0.12, 0.12):
                e = np.exp(-(((GX - head[0] - ex * s) / 0.5) ** 2 + ((GY - head[1] + 0.05 * s) / 0.4) ** 2))
                img = np.maximum(img, e * look * 0.8)
    out = downsample(np.clip(img, 0, 1), SS)
    fade = smoothstep(0.0, 0.8, t) * (1 - smoothstep(19.2, 19.95, t))
    # a camera timestamp, like a security monitor
    from oled import draw_text
    tl = np.zeros((H, W), np.float32)
    draw_text(tl, "CAM 04", 26, 2, v=0.4)
    if (f // 5) % 2 == 0:
        tl[3:6, 64:67] = 0.6
    return np.clip(np.maximum(out, tl) * fade, 0, 1)


frames = [frame(f) for f in range(T)]
finish("54_shambler", frames, [DUR] * T)
