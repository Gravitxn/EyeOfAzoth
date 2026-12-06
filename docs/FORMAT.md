# Animation file format (.bin)

The keyboard's custom slot takes a 208 x 64 picture at 4 bits per pixel (16 shades of grey).

```
u16  frame_count                 (1-196)
u16  duration_ms  x frame_count  (per frame, little-endian)
6656 bytes        x frame_count  (208 x 64 / 2: two pixels per byte, the LEFT pixel in the LOW nibble,
                                  rows top to bottom)
```

A still image is one frame: `01 00 E8 03` followed by 6656 bytes.

Design notes learned the hard way:
- The keyboard draws its own status icons over roughly the outer 24 pixels on the left and right.
  Keep anything important between x = 24 and x = 184.
- Mostly-black scenes look far better on the OLED than grey ones, and use less power.
- Ordered (Bayer) dithering helps smooth gradients; skip it for flat scenes, where it just speckles.
- A full 196-frame file takes about 80 seconds to upload over the original 2.4 GHz receiver.
