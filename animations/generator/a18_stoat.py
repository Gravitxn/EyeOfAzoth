"""#18 Is that a stoat? How did you get in here? This is supposed to be serious!
A classified briefing types itself out. A stoat pops up, has a look round, stands up to
inspect the redactions, does a little hop, and bounds off. The briefing is not amused."""
import numpy as np
from oled import W, H, downsample, finish, draw_text, smoothstep, keyframes
from stoat import draw_stoat

T, DUR, SS = 196, 102, 3
GROUND = 61.0
LINES = [(4, "CLASSIFIED BRIEFING", 0.95), (15, "SUBJECT: ########", 0.6), (24, "LOCATION: ####  ######", 0.6),
         (33, "THREAT LEVEL: SEVERE", 0.6)]


def text_layer(t, seconds_in):
    img = np.zeros((H, W), np.float32)
    shown = smoothstep(0.0, 0.4, seconds_in)
    k = 0
    for y, s, v in LINES:
        n = int(np.clip((t - 0.4 - k * 0.9) * 16, 0, len(s)))
        x = 30
        for ch in s[:n]:
            if ch == "#":
                img[y - 1:y + 8, x - 1:x + 5] = 0.42             # redaction bar
            else:
                draw_text(img, ch, x, y, v=v)
            x += 6
        k += 1
    img[12, 30:178] = 0.25                                     # rule under the header
    # the reaction line, after the stoat's visit
    if t > 16.6:
        s = "...SERIOUSLY?" if t < 18.2 else "...SERIOUSLY?"
        n = int(np.clip((t - 16.6) * 10, 0, len(s)))
        draw_text(img, s[:n], 30, 44, v=0.9)
    return img * shown


def stoat_state(t):
    """Where the stoat is and what it's doing."""
    if t < 4.2 or t > 16.2:
        return None
    if t < 7.2:   # peeking up from below, looking about
        rise = keyframes(t, [(4.2, 14.0), (4.8, 6.0), (5.2, 7.0), (6.7, 6.0), (7.2, 0.0)])
        head = keyframes(t, [(4.2, 0.6), (5.3, 0.6), (5.6, 0.2), (6.0, 0.2), (6.3, 0.9), (7.2, 0.3)])
        facing = 1 if t < 6.1 else -1
        return dict(x=70, y=GROUND + rise, a=np.pi / 2 * 0.9, facing=facing, arch=0.1, head=head, gait=None,
                    sniff=t * 30, tail_lift=-0.2)
    if t < 9.0:   # bounds to the middle
        u = (t - 7.2) / 1.8
        x = 70 + (104 - 70) * u
        g = 2 * np.pi * 2.6 * (t - 7.2)
        hop = abs(np.sin(g / 2)) * 3
        return dict(x=x, y=GROUND - hop, a=0.12 * np.sin(g), facing=1, arch=0.6 + 0.6 * np.sin(g), head=0.0,
                    gait=g, tail_lift=0.3)
    if t < 13.6:  # stands up, looks at us, sniffs, tilts its head
        up = smoothstep(9.0, 9.5, t)
        head = keyframes(t, [(9.4, 0.0), (10.2, 0.0), (10.6, -0.25), (11.6, -0.25), (12.0, 0.35), (13.0, 0.35), (13.6, 0.0)])
        blink = 11.0 < t < 11.15 or 12.7 < t < 12.85
        return dict(x=104, y=GROUND, a=np.pi / 2 * 0.92 * up + 0.1 * (1 - up), facing=1, arch=0.15 + 0.4 * (1 - up),
                    head=head, gait=None if up > 0.5 else 0.0, sniff=t * 26 if 10.0 < t < 11.4 else 0, blink=blink,
                    tail_lift=-0.25 + 0.5 * (1 - up))
    if t < 14.6:  # the little hop (a stoat "war dance")
        u = (t - 13.6) / 1.0
        hop = np.sin(np.pi * u) * 9
        return dict(x=104 + 3 * np.sin(2 * np.pi * u), y=GROUND - hop, a=0.2 + 0.9 * np.sin(np.pi * u),
                    facing=1 if u < 0.5 else -1, arch=0.9, head=0.3, gait=None, tail_lift=0.9)
    u = (t - 14.6) / 1.6     # bounds off to the right
    g = 2 * np.pi * 2.8 * (t - 14.6)
    return dict(x=104 + 110 * u ** 1.2, y=GROUND - abs(np.sin(g / 2)) * 3, a=0.12 * np.sin(g), facing=1,
                arch=0.6 + 0.6 * np.sin(g), head=0.0, gait=g, tail_lift=0.35)


def frame(f):
    t = f * DUR / 1000.0
    txt = text_layer(t, t)
    # flicker of embarrassment on the header when it stands up
    out = txt.copy()
    st = stoat_state(t)
    if st is not None:
        v, m = draw_stoat(SS, W, H, scale=1.35, **st)
        vm = downsample(v, SS); mm = downsample(m, SS)
        if t < 7.2:   # behind the bottom edge while peeking
            vm *= 1.0
        out = out * (1 - mm) + vm
    if t > 19.1:
        out *= 1 - smoothstep(19.1, 19.95, t)
    return np.clip(out, 0, 1)


frames = [frame(f) for f in range(T)]
finish("18_stoat", frames, [DUR] * T)
