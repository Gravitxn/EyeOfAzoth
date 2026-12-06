"""#36 Pay the toll or suffer the consequences.
A boat glides out of the fog with a lantern at its prow. The hooded ferryman stops in front of you
and holds out a bony hand. PAY THE TOLL. You don't. Two eyes kindle in the hood. The fog swallows
everything... and when it thins, the river is empty."""
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep, keyframes, spline, lit, capsule

T, DUR, SS = 196, 102, 3
WATER = 44.0
gy, gx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
GX, GY = (gx + 0.5) / SS, (gy + 0.5) / SS
r = np.random.default_rng(36)
FOG = gaussian_filter(r.random((H, W * 2)).astype(np.float32), (2, 9))
FOG = (FOG - FOG.min()) / (FOG.max() - FOG.min())


def frame(f):
    t = f * DUR / 1000.0
    bx = keyframes(t, [(0.0, -50.0), (5.2, 100.0), (20.0, 100.0)])
    gone = smoothstep(15.0, 15.2, t)                       # vanished inside the fog surge
    reach = smoothstep(7.0, 8.4, t) * (1 - smoothstep(13.6, 14.4, t))
    eyes = smoothstep(12.2, 12.6, t) * (1 - smoothstep(14.6, 15.0, t))
    bob = 0.6 * np.sin(2 * np.pi * 0.5 * t)
    pole_phase = np.sin(2 * np.pi * 0.45 * t) * (t < 5.4)
    lantern = 0.75 + 0.15 * np.sin(2 * np.pi * 3.3 * t) + 0.1 * np.sin(2 * np.pi * 7.1 * t)
    img = 0.03 + 0.05 * (GY / H)
    lx, ly = bx + 26, WATER - 13 + bob
    glow = np.exp(-(((GX - lx) / 16) ** 2 + ((GY - ly) / 12) ** 2)) * lantern * (1 - gone)
    # water with the lantern's broken reflection
    wat = GY > WATER
    rip = (np.sin(GY * 4.2 + np.sin(GX * 0.3 + t * 1.5) * 2) > 0.55)
    refl = np.exp(-((GX - lx) / (3 + (GY - WATER) * 0.6)) ** 2) * rip * lantern * (1 - gone) * 0.5
    img = np.where(wat, 0.04 + 0.03 * rip + refl, img + glow * 0.25)
    if gone < 1:
        c = Canvas(SS, 0.0); robe = Canvas(SS, 0.0); bone = Canvas(SS, 0.0)
        hull_y = WATER + bob
        c.poly(spline([(bx - 28, hull_y - 4), (bx + 28, hull_y - 4), (bx + 33, hull_y - 8), (bx + 22, hull_y + 2.5), (bx - 22, hull_y + 2.5),
                       (bx - 31, hull_y - 7)], n=6), 1.0)
        # the ferryman: a tall hooded robe
        fx = bx - 4
        robe.poly(spline([(fx - 7, hull_y - 4), (fx - 5, hull_y - 22), (fx - 4.5, hull_y - 31), (fx, hull_y - 36), (fx + 4.8, hull_y - 32),
                          (fx + 5.5, hull_y - 24), (fx + 8, hull_y - 4)], n=6), 1.0)
        # the pole, pushed through the water while gliding
        ptop = (fx - 3 + 2 * pole_phase, hull_y - 38)
        pbot = (fx - 16 - 4 * pole_phase, hull_y + 8)
        if t > 5.4:
            ptop, pbot = (fx - 6, hull_y - 37), (fx - 9, hull_y + 8)
        c.line([ptop, pbot], 1.0, 0.9)
        # the outstretched arm and open bony hand
        sh = (fx + 3.5, hull_y - 25)
        hand = (fx + 7 + 12 * reach, hull_y - 22 + 2 * reach)
        capsule(robe, sh, hand, 2.3, 1.6, 1.0)
        if reach > 0.3:
            for k in range(4):
                bone.line([(hand[0] + 0.5, hand[1] - 0.2 + k * 0.6), (hand[0] + 4.2, hand[1] - 1.2 + k * 0.9)], 1.0, 0.45)
        # lantern on its hook at the prow
        c.line([(bx + 30, hull_y - 7), (bx + 30, hull_y - 15), (lx, ly - 2)], 1.0, 0.6)
        m = np.clip(c.raw() + robe.raw(), 0, 1)
        side = lit(m, light=(0.9, -0.3, 0.4), blur=2 * SS, base=1.0, amb=0.1)
        shape = 0.02 + 0.32 * side * np.exp(-((GX - lx) / 45) ** 2)
        img = img * (1 - m) + m * shape
        img = np.where(bone.raw() > 0.3, 0.6, img)
        rim = Canvas(SS, 0.0)
        rim.line([(bx - 31, hull_y - 7), (bx - 26, hull_y - 4.2), (bx + 26, hull_y - 4.2), (bx + 33, hull_y - 8)], 1.0, 0.7)
        img = np.where(rim.raw() > 0.4, 0.12 + 0.35 * np.exp(-((GX - lx) / 30) ** 2), img)
        lamp = np.exp(-(((GX - lx) / 1.6) ** 2 + ((GY - ly) / 2.0) ** 2))
        img = np.maximum(img, lamp * lantern * (1 - gone))
        # two eyes kindle deep in the hood
        for ex in (-1.4, 1.4):
            e = np.exp(-(((GX - (fx + 1.5 + ex)) / 0.6) ** 2 + ((GY - (hull_y - 30.5)) / 0.45) ** 2))
            img = np.maximum(img, e * eyes)
    out = downsample(np.clip(img, 0, 1), SS)
    # drifting fog, and the surge that swallows the boat
    surge = smoothstep(13.8, 15.0, t) * (1 - smoothstep(15.4, 18.0, t))
    off = int(f / T * W) % W
    fog = FOG[:, off:off + W]
    out = out + (0.1 + 0.45 * surge) * fog * (0.5 + 0.5 * np.arange(H)[:, None] / H) + 0.18 * surge
    tl = np.zeros((H, W), np.float32)
    if 8.8 < t < 13.8:
        draw_text(tl, "PAY THE TOLL.", 104 - 39, 55, v=0.8 * smoothstep(8.8, 9.6, t) * (1 - smoothstep(11.8, 12.2, t)))
        draw_text(tl, "OR ELSE.", 104 - 24, 55, v=0.85 * smoothstep(12.2, 12.6, t) * (1 - smoothstep(13.4, 13.8, t)))
    out = np.maximum(out, tl)
    return np.clip(out * smoothstep(-0.1, 0.6, t) if t < 0.6 else out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("36_toll", frames, [DUR] * T)
