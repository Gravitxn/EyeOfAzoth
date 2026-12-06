"""#27 Sine waves jitter. There's no audio. I hope they aren't calling for help...
An oscilloscope with nothing plugged in. The trace twitches, then swells in a pattern:
short short short, long long long, short short short. Again, weaker. The last letter never finishes."""
import numpy as np
from scipy.ndimage import gaussian_filter
from oled import W, H, Canvas, downsample, finish, draw_text, smoothstep

T, DUR, SS = 196, 102, 3
U = 0.17                                           # morse unit (s)
X0, X1 = 26, 182                                   # trace area (inside the icon zones)
WINDOW = 2.4                                       # seconds of signal shown across the screen


def morse(code, start):
    """list of (on_start, on_end) for a code string like '... --- ...'"""
    out, t = [], start
    for ch in code:
        if ch == ' ':
            t += 2 * U
            continue
        d = U if ch == '.' else 3 * U
        out.append((t, t + d)); t += d + U
    return out


SOS1 = morse('... --- ...', 4.4)
SOS2 = morse('... --- ..', 12.8)                  # cut short


def env(tau):
    e = 0.0
    for s, k in ((SOS1, 1.0), (SOS2, 0.6)):
        for a, b in s:
            e = max(e, k * smoothstep(a - 0.03, a + 0.03, tau) * (1 - smoothstep(b - 0.03, b + 0.03, tau)))
    return e


def frame(f):
    t = f * DUR / 1000.0
    img = np.zeros((H, W), np.float32)
    # graticule: dotted grid
    for gxp in range(X0, X1 + 1, 13):
        img[2:62:2, gxp] = 0.12
    for gyp in range(6, 62, 9):
        img[gyp, X0:X1:2] = 0.12
    img[32, X0:X1] = 0.18
    r = np.random.default_rng(f)
    c = Canvas(SS, 0.0)
    pts = []
    for x in np.linspace(X0, X1, 260):
        tau = t - (X1 - x) / (X1 - X0) * WINDOW
        e = env(tau)
        carrier = np.sin(2 * np.pi * 9.0 * tau * 1.0 + x * 0.55)
        idle = 1.4 * np.sin(x * 0.21 + t * 3.1) * (0.6 + 0.4 * np.sin(t * 0.7))
        y = 32 - (idle * (1 - e) + 19 * e * carrier) + r.normal(0, 0.45 + 0.6 * e)
        pts.append((x, y))
    c.line(pts, 1.0, 0.9)
    trace = c.array()
    glow = gaussian_filter(trace, 1.8) * 1.2
    img = np.maximum(img, np.maximum(trace * 0.95, glow))
    # labels
    draw_text(img, "CH1", X0 + 2, 1, v=0.35)
    draw_text(img, "NO INPUT", X1 - 48, 1, v=0.35 + 0.25 * ((f // 6) % 2))
    draw_text(img, "0.0V", X0 + 2, 56, v=0.3)
    return np.clip(img, 0, 1)


frames = [frame(f) for f in range(T)]
finish("27_sine_sos", frames, [DUR] * T)
