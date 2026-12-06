"""00 Test still: one frame (the black hole's Einstein-ring moment) with a greeting.
Tiny (111 packets), so it's the safest first upload when trying a new keyboard or receiver."""
import os, struct, numpy as np
from oled import W, H, OUT, to_azoth_bin, preview_gif, draw_text, text_width

src = os.path.join(OUT, "02_black_hole.bin")
if not os.path.exists(src):
    raise SystemExit("Run a02_black_hole.py first.")
b = open(src, "rb").read()
n = struct.unpack_from("<H", b, 0)[0]
off = 2 + 2 * n
f = np.frombuffer(b, np.uint8, 6656, off + 40 * 6656)
lv = np.empty(W * H, np.uint8); lv[0::2] = f & 15; lv[1::2] = f >> 4
img = lv.reshape(H, W) / 15.0
img[55:64, :] = 0.0
msg = "HELLO FROM THE DARK"
draw_text(img, msg, (W - text_width(msg)) / 2, 56, v=1.0)
lev = np.clip(np.rint(img * 15), 0, 15).astype(np.uint8)
open(os.path.join(OUT, "00_test_still.bin"), "wb").write(to_azoth_bin([lev], [1000]))
preview_gif([lev], [1000], os.path.join(OUT, "00_test_still_preview.gif"))
print("00_test_still: 1 frame")
