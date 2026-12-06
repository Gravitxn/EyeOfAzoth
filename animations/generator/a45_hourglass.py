"""#45 Time is of the essence! At least, that's what I keep telling myself as each grain of sand falls...
An hourglass under a lamp. The top drains (with the little dip in the middle), a thin stream falls,
the pile grows. At the end it's turned over, full again."""
import numpy as np
from scipy.ndimage import rotate
from oled import W, H, downsample, finish, smoothstep

T, DUR, SS = 196, 102, 3
CX, CY, HH = 104.0, 32.0, 21.0                   # centre and half-height of the glass
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS - CX, (gy + 0.5) / SS - CY


def width(y):
    a = np.clip(np.abs(y), 0, HH)
    return 0.9 + 10.5 * np.sin(np.pi * a / (HH * 1.2)) ** 1.2


def scene(t):
    drain = smoothstep(0.3, 17.5, t)
    img = 0.03 + 0.06 * np.exp(-((GX / 50) ** 2 + (GY / 30) ** 2))
    w = width(GY)
    inside = (np.abs(GX) < w) & (np.abs(GY) < HH)
    # top sand: level drops; a funnel dip over the neck
    level = -1 - (HH - 2) * (1 - drain) ** 0.9
    dip = 5 * np.exp(-(GX / 3) ** 2) * (drain > 0.02) * (1 - drain)
    top = inside & (GY < -0.6) & (GY > level + dip)
    # bottom pile: a cone that grows
    ph = (HH - 3) * drain ** 0.75
    pile = inside & (GY > HH - 1 - ph * (1 - np.abs(GX) / 10.5).clip(0, 1) ** 0.9) & (GY > 0)
    sand = top | pile
    grain = 0.42 + 0.12 * np.sin(GX * 9 + GY * 7)
    img = np.where(inside, 0.07 + 0.05 * (np.abs(GX) > w - 1.2), img)
    img = np.where(sand, grain * (0.8 + 0.2 * (GX < 0)), img)
    # the falling stream, with grains running down it
    if 0.02 < drain < 0.995:
        stream = (np.abs(GX) < 0.45) & (GY > -0.6) & (GY < HH - 1 - ph)
        run = (np.sin(GY * 3 - t * 40) > -0.2)
        img = np.where(stream & run, 0.6, img)
    # glass outline (catching the light on the left) and the wooden frame
    edge = inside & (np.abs(GX) > w - 0.8)
    img = np.where(edge, 0.3 + 0.25 * (GX < 0), img)
    for yp in (-HH - 2.2, HH + 2.2):
        img = np.where((np.abs(GY - yp) < 1.8) & (np.abs(GX) < 15), 0.22 + 0.1 * (GY - yp < 0), img)
    for xp in (-13.5, 13.5):
        img = np.where((np.abs(GX - xp) < 1.0) & (np.abs(GY) < HH + 1), 0.18 + 0.08 * (xp < 0), img)
    return img


FULL = scene(0.0)


def frame(f):
    t = f * DUR / 1000.0
    if t < 18.0:
        img = scene(t)
    else:                                         # turned over: the drained glass upside down = full again
        ang = 180 * smoothstep(18.0, 19.6, t)
        img = rotate(scene(17.99), ang, reshape=False, order=1, mode="constant", cval=0.03)
        if ang >= 179.9:
            img = FULL
    return downsample(np.clip(img, 0, 1), SS)


frames = [frame(f) for f in range(T)]
finish("45_hourglass", frames, [DUR] * T)
