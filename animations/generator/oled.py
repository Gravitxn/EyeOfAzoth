"""Shared toolkit for Eye of Azoth animations.

Target: the ROG Azoth (M701) OLED custom-image slot.
  - 208 x 64 pixels, 16 grey levels (4 bits per pixel)
  - at most 196 frames, each with its own duration in ms
  - binary layout (from OpenAzoth docs/PROTOCOL.md, MIT):
      u16 frame_count, u16 duration_ms per frame, then frames back to back;
      each frame is 6656 bytes, 2 pixels per byte, LEFT pixel in the LOW nibble.

Frames are float arrays in [0, 1], shape (64, 208). Render at a higher
resolution and pass `ss` to `downsample` for smooth edges.
"""
import os
import struct
import numpy as np
from PIL import Image

W, H = 208, 64
MAX_FRAMES = 196
FRAME_BYTES = W * H // 2

# 4x4 ordered (Bayer) dither: stable between frames, so it doesn't shimmer.
_BAYER4 = np.array([[0, 8, 2, 10],
                    [12, 4, 14, 6],
                    [3, 11, 1, 9],
                    [15, 7, 13, 5]], dtype=np.float32) / 16.0 - 0.5
_DITHER = np.tile(_BAYER4, (H // 4, W // 4))


def downsample(img, ss):
    """Average ss x ss blocks (supersampling anti-alias)."""
    if ss == 1:
        return img
    h, w = img.shape
    return img.reshape(h // ss, ss, w // ss, ss).mean(axis=(1, 3))


def quantize(frame, dither=True, gamma=1.0):
    """Float [0,1] (64x208) -> uint8 levels 0..15."""
    f = np.clip(frame, 0.0, 1.0) ** gamma
    v = f * 15.0
    if dither:
        v = v + _DITHER * 0.9
    return np.clip(np.rint(v), 0, 15).astype(np.uint8)


def pack_frame(levels):
    flat = levels.reshape(-1)
    return (flat[0::2] | (flat[1::2] << 4)).astype(np.uint8).tobytes()


def to_azoth_bin(levels_list, durations_ms):
    assert 1 <= len(levels_list) <= MAX_FRAMES, len(levels_list)
    assert len(levels_list) == len(durations_ms)
    out = bytearray(struct.pack("<H", len(levels_list)))
    for d in durations_ms:
        out += struct.pack("<H", int(max(1, min(0xFFFF, d))))
    for lv in levels_list:
        assert lv.shape == (H, W)
        out += pack_frame(lv)
    return bytes(out)


def preview_gif(levels_list, durations_ms, path, scale=4, pixel_gap=True):
    """Upscaled preview that mimics the OLED: white-ish pixels on black."""
    pal = []
    for i in range(16):
        g = round(i * 255 / 15)
        pal += [g, g, min(255, g + 6)]  # tiny cool tint like a mono OLED
    pal += [0, 0, 0] * (256 - 16)
    frames = []
    for lv in levels_list:
        big = np.kron(lv, np.ones((scale, scale), dtype=np.uint8))
        if pixel_gap and scale >= 4:
            big[scale - 1::scale, :] = (big[scale - 1::scale, :] * 0.6).astype(np.uint8)
            big[:, scale - 1::scale] = (big[:, scale - 1::scale] * 0.6).astype(np.uint8)
        p = Image.fromarray(big.astype(np.uint8), mode="P")
        p.putpalette(pal)
        frames.append(p)
    # GIF timing is in 10 ms units
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=[max(20, int(round(d / 10.0)) * 10) for d in durations_ms],
                   loop=0, disposal=1, optimize=False)


OUT = os.environ.get("AZOTH_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"))


def finish(name, frames, durations_ms, outdir=None, dither=True, gamma=1.0):
    """Quantize, write <name>.bin (keyboard format) and <name>_preview.gif."""
    outdir = outdir or OUT
    os.makedirs(outdir, exist_ok=True)
    levels = [quantize(f, dither=dither, gamma=gamma) for f in frames]
    data = to_azoth_bin(levels, durations_ms)
    with open(f"{outdir}/{name}.bin", "wb") as fh:
        fh.write(data)
    preview_gif(levels, durations_ms, f"{outdir}/{name}_preview.gif")
    total = sum(durations_ms) / 1000
    print(f"{name}: {len(levels)} frames, {total:.1f} s loop, {len(data)} bytes")
    return levels


# ---------- small helpers used by many scenes ----------

def grid(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return y, x


def soft_disc(y, x, cy, cx, r, soft=1.0):
    d = np.sqrt((y - cy) ** 2 + (x - cx) ** 2)
    return np.clip((r - d) / soft + 0.5, 0, 1)


def value_noise_1d(n, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out = np.zeros(n, np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        k = max(2, n // (32 >> o) if (32 >> o) else n)
        pts = rng.random(k + 1).astype(np.float32)
        pts[-1] = pts[0]  # periodic
        xs = np.linspace(0, k, n, endpoint=False)
        i = xs.astype(int)
        t = xs - i
        t = t * t * (3 - 2 * t)
        out += amp * (pts[i] * (1 - t) + pts[i + 1] * t)
        total += amp
        amp *= 0.5
    return out / total


# ---------- 5x7 pixel font (hand-made for this project) ----------
_F = {
'A': [".###.","#...#","#...#","#####","#...#","#...#","#...#"],
'B': ["####.","#...#","#...#","####.","#...#","#...#","####."],
'C': [".###.","#...#","#....","#....","#....","#...#",".###."],
'D': ["####.","#...#","#...#","#...#","#...#","#...#","####."],
'E': ["#####","#....","#....","####.","#....","#....","#####"],
'F': ["#####","#....","#....","####.","#....","#....","#...."],
'G': [".###.","#...#","#....","#.###","#...#","#...#",".####"],
'H': ["#...#","#...#","#...#","#####","#...#","#...#","#...#"],
'I': [".###.","..#..","..#..","..#..","..#..","..#..",".###."],
'J': ["..###","...#.","...#.","...#.","...#.","#..#.",".##.."],
'K': ["#...#","#..#.","#.#..","##...","#.#..","#..#.","#...#"],
'L': ["#....","#....","#....","#....","#....","#....","#####"],
'M': ["#...#","##.##","#.#.#","#.#.#","#...#","#...#","#...#"],
'N': ["#...#","#...#","##..#","#.#.#","#..##","#...#","#...#"],
'O': [".###.","#...#","#...#","#...#","#...#","#...#",".###."],
'P': ["####.","#...#","#...#","####.","#....","#....","#...."],
'Q': [".###.","#...#","#...#","#...#","#.#.#","#..#.",".##.#"],
'R': ["####.","#...#","#...#","####.","#.#..","#..#.","#...#"],
'S': [".####","#....","#....",".###.","....#","....#","####."],
'T': ["#####","..#..","..#..","..#..","..#..","..#..","..#.."],
'U': ["#...#","#...#","#...#","#...#","#...#","#...#",".###."],
'V': ["#...#","#...#","#...#","#...#","#...#",".#.#.","..#.."],
'W': ["#...#","#...#","#...#","#.#.#","#.#.#","#.#.#",".#.#."],
'X': ["#...#","#...#",".#.#.","..#..",".#.#.","#...#","#...#"],
'Y': ["#...#","#...#",".#.#.","..#..","..#..","..#..","..#.."],
'Z': ["#####","....#","...#.","..#..",".#...","#....","#####"],
'0': [".###.","#...#","#..##","#.#.#","##..#","#...#",".###."],
'1': ["..#..",".##..","..#..","..#..","..#..","..#..",".###."],
'2': [".###.","#...#","....#","...#.","..#..",".#...","#####"],
'3': ["####.","....#","....#",".###.","....#","....#","####."],
'4': ["...#.","..##.",".#.#.","#..#.","#####","...#.","...#."],
'5': ["#####","#....","####.","....#","....#","#...#",".###."],
'6': ["..##.",".#...","#....","####.","#...#","#...#",".###."],
'7': ["#####","....#","...#.","..#..",".#...",".#...",".#..."],
'8': [".###.","#...#","#...#",".###.","#...#","#...#",".###."],
'9': [".###.","#...#","#...#",".####","....#","...#.",".##.."],
' ': [".....",".....",".....",".....",".....",".....","....."],
'.': [".....",".....",".....",".....",".....",".##..",".##.."],
',': [".....",".....",".....",".....",".##..","..#..",".#..."],
'!': ["..#..","..#..","..#..","..#..","..#..",".....","..#.."],
'?': [".###.","#...#","....#","...#.","..#..",".....","..#.."],
"'": ["..#..","..#..",".#...",".....",".....",".....","....."],
'"': [".#.#.",".#.#.",".....",".....",".....",".....","....."],
'-': [".....",".....",".....",".###.",".....",".....","....."],
'_': [".....",".....",".....",".....",".....",".....","#####"],
':': [".....",".##..",".##..",".....",".##..",".##..","....."],
';': [".....",".##..",".##..",".....",".##..","..#..",".#..."],
'/': ["....#","....#","...#.","..#..",".#...","#....","#...."],
'>': [".#...","..#..","...#.","....#","...#.","..#..",".#..."],
'<': ["...#.","..#..",".#...","#....",".#...","..#..","...#."],
'(': ["...#.","..#..",".#...",".#...",".#...","..#..","...#."],
')': [".#...","..#..","...#.","...#.","...#.","..#..",".#..."],
'[': [".###.",".#...",".#...",".#...",".#...",".#...",".###."],
']': [".###.","...#.","...#.","...#.","...#.","...#.",".###."],
'#': [".#.#.",".#.#.","#####",".#.#.","#####",".#.#.",".#.#."],
'%': ["##...","##..#","...#.","..#..",".#...","#..##","...##"],
'+': [".....","..#..","..#..","#####","..#..","..#..","....."],
'=': [".....",".....","#####",".....","#####",".....","....."],
'*': [".....","#.#.#",".###.","#####",".###.","#.#.#","....."],
'|': ["..#..","..#..","..#..","..#..","..#..","..#..","..#.."],
'@': [".###.","#...#","#.###","#.#.#","#.###","#....",".####"],
'&': [".##..","#..#.","#.#..",".#...","#.#.#","#..#.",".##.#"],
'$': ["..#..",".####","#.#..",".###.","..#.#","####.","..#.."],
'^': ["..#..",".#.#.","#...#",".....",".....",".....","....."],
}
FONT = {k: np.array([[c == '#' for c in row] for row in v], dtype=np.float32) for k, v in _F.items()}


def text_width(s, spacing=1):
    return len(s) * (5 + spacing) - spacing if s else 0


def draw_text(img, s, x, y, v=1.0, spacing=1, scale=1, mode="max"):
    """Draw text into a float image at native pixels (x, y top-left). Scale for bigger blocky text."""
    s = s.upper()
    cx = int(round(x))
    for ch in s:
        g = FONT.get(ch, FONT['?'])
        if scale > 1:
            g = np.kron(g, np.ones((scale, scale), np.float32))
        gh, gw = g.shape
        y0, x0 = int(round(y)), cx
        ys0, xs0 = max(0, -y0), max(0, -x0)
        ys1, xs1 = min(gh, img.shape[0] - y0), min(gw, img.shape[1] - x0)
        if ys1 > ys0 and xs1 > xs0:
            region = img[y0 + ys0:y0 + ys1, x0 + xs0:x0 + xs1]
            gg = g[ys0:ys1, xs0:xs1] * v
            if mode == "max":
                np.maximum(region, gg, out=region)
            else:  # "set": overwrite where glyph pixels are on
                region[gg > 0] = gg[gg > 0]
        cx += (5 + spacing) * scale
    return cx


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ease(t):
    """0..1 -> 0..1 ease in-out."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Canvas:
    """Painter's-order vector drawing at supersampled resolution (coords in output px)."""

    def __init__(self, ss=3, bg=0.0):
        from PIL import ImageDraw
        self.ss = ss
        self.im = Image.new("F", (W * ss, H * ss), float(bg))
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        s = self.ss
        return [(x * s, y * s) for x, y in pts]

    def poly(self, pts, v):
        self.d.polygon(self._p(pts), fill=float(v))

    def rect(self, x0, y0, x1, y1, v):
        s = self.ss
        self.d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=float(v))

    def ellipse(self, cx, cy, rx, ry, v):
        s = self.ss
        self.d.ellipse([(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s], fill=float(v))

    def line(self, pts, v, width=1.0):
        self.d.line(self._p(pts), fill=float(v), width=max(1, int(round(width * self.ss))), joint="curve")

    def array(self):
        return downsample(np.asarray(self.im, dtype=np.float32), self.ss)

    def raw(self):
        return np.asarray(self.im, dtype=np.float32)


def rot(pts, cx, cy, a):
    c, s = np.cos(a), np.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def ik2(sx, sy, hx, hy, l1, l2, bend=1):
    """Two-bone IK: returns elbow point. bend=+1/-1 picks the elbow side."""
    dx, dy = hx - sx, hy - sy
    d = min(np.hypot(dx, dy), l1 + l2 - 1e-3)
    a = np.arctan2(dy, dx)
    cosA = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    A = np.arccos(np.clip(cosA, -1, 1))
    return sx + l1 * np.cos(a + bend * A), sy + l1 * np.sin(a + bend * A)


def keyframes(t, keys):
    """keys: list of (time, value) sorted; eased interpolation. value can be tuple."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * u for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * u
    return keys[-1][1]


# ---------- smoother, more lifelike shapes ----------

def spline(pts, closed=True, n=8):
    """Catmull-Rom spline through control points -> dense polyline (for curvy outlines)."""
    P = list(pts)
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[i - 1]), np.array(P[i]), np.array(P[i + 1]), np.array(P[i + 2]))
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((float(q[0]), float(q[1])))
    if not closed:
        out.append(tuple(map(float, pts[-1])))
    return out


def lit(mask, light=(0.5, -0.7, 0.55), blur=2.5, base=0.25, amb=0.35):
    """Fake 3D lighting for a 2D silhouette: normals from the blurred mask's gradient.
    mask: float [0,1] at any resolution; light: (x, y, z) direction towards the light
    (screen x right, y down, z towards viewer). Returns brightness inside the mask."""
    from scipy.ndimage import gaussian_filter
    m = gaussian_filter(mask.astype(np.float32), blur)
    gy_, gx_ = np.gradient(m)
    k = 1.0 / (blur * 0.6)
    nx, ny, nz = -gx_ / k * 2.2, -gy_ / k * 2.2, np.ones_like(m) * 0.9
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    lx, ly, lz = light
    ln = np.sqrt(lx * lx + ly * ly + lz * lz)
    lam = np.clip((nx * lx + ny * ly + nz * lz) / (norm * ln), 0, 1)
    return mask * base * (amb + (1 - amb) * lam)


# The keyboard draws its own status icons over the left and right edges of custom
# animations (seen on an M701, firmware 4.00.18). Keep important content inside this band.
SAFE_X0, SAFE_X1 = 24, 184


def capsule(c, p0, p1, r0, r1, v):
    """A tapered limb from p0 (radius r0) to p1 (radius r1) on a Canvas."""
    (x0, y0), (x1, y1) = p0, p1
    a = np.arctan2(y1 - y0, x1 - x0)
    nx, ny = -np.sin(a), np.cos(a)
    c.poly([(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1),
            (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)], v)
    c.ellipse(x0, y0, r0, r0, v)
    c.ellipse(x1, y1, r1, r1, v)


def rain(f, n=70, seed=3, speed=7.0, slant=1.5, length=4.0, v=0.35, frames=MAX_FRAMES):
    """Looping rain streaks as a float image (64 x 208). Each drop wraps exactly once per loop."""
    r = np.random.default_rng(seed)
    img = np.zeros((H, W), np.float32)
    xs, ys, ks = r.uniform(0, W + 40, n), r.uniform(0, H, n), r.integers(1, 4, n)
    for x, y, k in zip(xs, ys, ks):
        # k whole trips down the screen per loop, so it loops seamlessly
        yy = (y + f / frames * (H + length) * k * speed / 3) % (H + length) - length
        xx = x - (yy + length) * slant / 4 - 20
        for i in range(int(length)):
            px, py = int(xx + i * slant / 4), int(yy + i)
            if 0 <= px < W and 0 <= py < H:
                img[py, px] = max(img[py, px], v * (0.5 + 0.5 * i / length))
    return img
