#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

Draws "Golden Yolk Sunrise": a single sunny-side-up egg with a glossy
intact yolk on golden sourdough toast, roasted tomato halves, fresh herbs,
a butter pat, and a cup of coffee at the edge of the frame -- everything
from one egg and plain kitchen ingredients.

Stdlib only. Writes a 1024x1024 PNG to
os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")/entry.png.
Deterministic: no clock, no unseeded randomness.
"""

import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- buffer
buf = bytearray(W * H * 3)


def _blend(x, y, r, g, b, a):
    """Alpha-blend one pixel (a in 0..1)."""
    i = (y * W + x) * 3
    ia = 1.0 - a
    buf[i] = int(buf[i] * ia + r * a + 0.5)
    buf[i + 1] = int(buf[i + 1] * ia + g * a + 0.5)
    buf[i + 2] = int(buf[i + 2] * ia + b * a + 0.5)


def row_fill(y, x0, x1, rgb):
    """Fill one horizontal run with a solid colour (fast slice write)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x0 > x1:
        return
    i0 = (y * W + x0) * 3
    i1 = (y * W + x1 + 1) * 3
    buf[i0:i1] = bytes(rgb) * (x1 - x0 + 1)


def disc(cx, cy, r, rgb, alpha=1.0):
    """Filled circle. alpha < 1 blends per pixel."""
    r = int(r)
    for dy in range(-r, r + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        hw = int(math.sqrt(max(0, r * r - dy * dy)))
        if alpha >= 1.0:
            row_fill(y, cx - hw, cx + hw, rgb)
        else:
            for x in range(cx - hw, cx + hw + 1):
                if 0 <= x < W:
                    _blend(x, y, rgb[0], rgb[1], rgb[2], alpha)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0):
    """Filled ellipse."""
    for dy in range(-ry, ry + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        t = 1.0 - (dy * dy) / float(ry * ry)
        hw = int(rx * math.sqrt(max(0.0, t)))
        if alpha >= 1.0:
            row_fill(y, cx - hw, cx + hw, rgb)
        else:
            for x in range(cx - hw, cx + hw + 1):
                if 0 <= x < W:
                    _blend(x, y, rgb[0], rgb[1], rgb[2], alpha)


def ring_disc(cx, cy, r, c_inner, c_outer, rings=24):
    """Disc shaded as a radial gradient via concentric rings."""
    for k in range(rings, 0, -1):
        t = k / rings
        rr = int(r * t)
        col = tuple(
            int(c_inner[i] * (1.0 - t) + c_outer[i] * t + 0.5) for i in range(3)
        )
        disc(cx, cy, rr, col)


def round_rect(x0, y0, x1, y1, rad, rgb):
    """Filled rounded rectangle."""
    for y in range(y0, y1 + 1):
        if y < 0 or y >= H:
            continue
        if y < y0 + rad:
            dy = (y0 + rad) - y
            hw = int(math.sqrt(max(0, rad * rad - dy * dy)))
            row_fill(y, x0 + rad - hw, x1 - rad + hw, rgb)
        elif y > y1 - rad:
            dy = y - (y1 - rad)
            hw = int(math.sqrt(max(0, rad * rad - dy * dy)))
            row_fill(y, x0 + rad - hw, x1 - rad + hw, rgb)
        else:
            row_fill(y, x0, x1, rgb)


def lerp(c1, c2, t):
    return tuple(int(c1[i] * (1.0 - t) + c2[i] * t + 0.5) for i in range(3))


# Deterministic pseudo-random (LCG) for texture dots.
_seed = [1234567]


def rnd():
    _seed[0] = (_seed[0] * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed[0] / 0x7FFFFFFF


# ---------------------------------------------------------------- table
# Warm wooden table: vertical gradient + plank seams.
for y in range(H):
    t = y / (H - 1)
    row_fill(y, 0, W - 1, lerp((164, 108, 62), (122, 76, 40), t))
for py in (170, 340, 510, 680, 850):
    for y in range(py, py + 3):
        row_fill(y, 0, W - 1, (104, 64, 33))
# Soft warm light pooling from the top-left.
for dy in range(-260, 261):
    y = 120 + dy
    if 0 <= y < H:
        hw = int(math.sqrt(max(0, 260 * 260 - dy * dy)))
        for x in range(120 - hw, 120 + hw + 1):
            if 0 <= x < W:
                _blend(x, y, 255, 214, 150, 0.05)

# ---------------------------------------------------------------- napkin
round_rect(70, 130, 954, 920, 26, (244, 232, 205))
# Stitched inner border.
for x in range(92, 933, 14):
    row_fill(152, x, x + 7, (217, 196, 154))
    row_fill(898, x, x + 7, (217, 196, 154))
for y in range(174, 879, 14):
    row_fill(y, 92, 99, (217, 196, 154))
    row_fill(y, 925, 932, (217, 196, 154))

# ---------------------------------------------------------------- plate
# Soft shadow under the plate (pre-blended against napkin cream).
ellipse(512, 556, 348, 330, (196, 178, 138), alpha=0.55)
# Plate body: radial shading, cream white centre.
ring_disc(512, 530, 326, (255, 253, 244), (238, 228, 205), rings=26)
disc(512, 530, 288, (255, 253, 246))
# Thin rim ring.
for k in range(8):
    rr = 288 - k
    t = k / 8.0
    disc(512, 530, rr, lerp((232, 220, 196), (255, 253, 246), t))
disc(512, 530, 280, (255, 253, 246))

# ---------------------------------------------------------------- toast
# Golden sourdough slice, slightly low on the plate.
round_rect(298, 428, 702, 762, 42, (181, 119, 31))          # crust
round_rect(312, 442, 688, 748, 34, (243, 193, 79))          # crumb
# Toasted gradient: darker at the bottom edge.
for y in range(560, 749):
    t = (y - 560) / 189.0
    row_fill(y, 322, 678, lerp((243, 193, 79), (226, 154, 46), t * 0.7))
# Toast freckles (deterministic).
for _ in range(130):
    x = int(330 + rnd() * 340)
    y = int(460 + rnd() * 270)
    r = 2 + int(rnd() * 3)
    col = (201, 138, 38) if rnd() < 0.5 else (247, 212, 122)
    disc(x, y, r, col, alpha=0.7)

# ---------------------------------------------------------------- egg white
# Soft shadow of the white on the toast.
ellipse(506, 566, 218, 158, (214, 164, 74), alpha=0.45)
# Wobbly sunny-side-up white: ellipse whose edge ripples with the angle.
cxw, cyw, rxw, ryw = 500, 556, 208, 148
for dy in range(-ryw - 14, ryw + 15):
    y = cyw + dy
    if y < 0 or y >= H:
        continue
    ny = dy / ryw
    for dx in range(-rxw - 14, rxw + 15):
        x = cxw + dx
        if x < 0 or x >= W:
            continue
        nx = dx / rxw
        rr = math.sqrt(nx * nx + ny * ny)
        if rr > 1.15:
            continue
        ang = math.atan2(ny, nx)
        wob = (1.0 + 0.05 * math.sin(3 * ang + 0.7)
               + 0.035 * math.sin(5 * ang + 2.0)
               + 0.025 * math.sin(2 * ang + 4.0))
        if rr < wob:
            if rr > wob - 0.05:
                _blend(x, y, 233, 222, 196, 0.85)   # set white edge
            else:
                # Gentle sheen: brighter upper-left, warmer lower-right.
                t = (dx + dy) / 360.0 + 0.5
                col = lerp((255, 255, 252), (250, 240, 214), max(0.0, min(1.0, t)))
                _blend(x, y, col[0], col[1], col[2], 1.0)

# ---------------------------------------------------------------- yolk
# Glossy intact yolk: radial gradient, dark rim band, bright highlight.
ring_disc(505, 545, 96, (255, 194, 28), (239, 125, 0), rings=22)
# Yolk rim shadow: a 6px dark band at the edge, then restore the interior
# gradient so the band reads as shading, not a flat disc.
for k in range(6):
    rr = 96 - k
    disc(505, 545, rr, lerp((226, 110, 0), (255, 178, 20), k / 6.0))
ring_disc(505, 545, 90, (255, 194, 28), (243, 138, 4), rings=20)
# Warm rim light along the yolk's lower edge.
ellipse(505, 628, 52, 10, (255, 214, 90), alpha=0.55)
# Soft highlight, upper-left of the yolk.
ellipse(472, 512, 36, 22, (255, 236, 170), alpha=0.85)
ellipse(466, 508, 18, 11, (255, 248, 220), alpha=0.9)
# Tiny specular dot.
disc(458, 500, 6, (255, 252, 240))

# ---------------------------------------------------------------- tomato
def tomato_half(cx, cy, r):
    disc(cx, cy, r, (198, 52, 28))                       # skin
    disc(cx, cy, int(r * 0.86), (232, 87, 58))           # flesh
    disc(cx, cy, int(r * 0.62), (242, 130, 95))          # juicy centre
    disc(cx, cy, int(r * 0.2), (255, 217, 160))          # core
    for a in (0.5, 1.9, 3.3, 4.7):
        sx = cx + int(math.cos(a) * r * 0.45)
        sy = cy + int(math.sin(a) * r * 0.45)
        ellipse(sx, sy, 7, 4, (255, 224, 170))           # seeds
    ellipse(cx - int(r * 0.3), cy - int(r * 0.35), int(r * 0.3),
            int(r * 0.18), (255, 170, 130), alpha=0.7)   # gloss


tomato_half(712, 700, 56)
tomato_half(772, 636, 46)

# ---------------------------------------------------------------- herbs
def leaf(cx, cy, length, angle_deg):
    a = math.radians(angle_deg)
    ex = cx + int(math.cos(a) * length)
    ey = cy + int(math.sin(a) * length)
    # Leaf as a small tapered ellipse pair: draw two offset ellipses.
    mx, my = (cx + ex) // 2, (cy + ey) // 2
    ellipse(mx, my, length // 2, max(3, length // 5), (78, 143, 58), alpha=0.95)
    ellipse(mx, my, length // 3, max(2, length // 8), (93, 162, 68), alpha=0.9)


leaf(360, 470, 26, -35)
leaf(392, 452, 22, -70)
leaf(640, 470, 24, 25)
leaf(668, 500, 20, 60)
leaf(742, 742, 24, 120)
leaf(330, 700, 22, 200)
leaf(700, 560, 18, -15)

# Chopped chives sprinkled on the white.
for _ in range(26):
    x = int(360 + rnd() * 280)
    y = int(470 + rnd() * 170)
    row_fill(y, x, x + 6, (74, 138, 54))

# ---------------------------------------------------------------- butter
round_rect(330, 452, 402, 494, 8, (232, 185, 63))         # pat
round_rect(336, 458, 396, 488, 6, (255, 224, 138))        # top face
row_fill(460, 340, 392, (255, 240, 180))                  # melt gloss

# ---------------------------------------------------------------- coffee
# Cup at the top-right edge, half in frame.
ellipse(872, 196, 150, 132, (222, 205, 176), alpha=0.5)   # saucer shadow
disc(872, 188, 118, (239, 232, 218))                      # saucer
disc(872, 188, 96, (228, 218, 200))
disc(880, 176, 92, (247, 244, 236))                       # cup body
disc(880, 176, 76, (74, 46, 20))                          # coffee
disc(880, 176, 76, (74, 46, 20))
ellipse(872, 168, 46, 26, (140, 92, 52), alpha=0.8)       # crema swirl
ellipse(892, 184, 30, 16, (160, 110, 66), alpha=0.7)
disc(962, 176, 26, (247, 244, 236))                       # handle
disc(962, 176, 15, (164, 108, 62))

# ---------------------------------------------------------------- steam
# Three gentle wavy steam columns rising off the egg.
for base_x, phase, top_y in ((430, 0.0, 300), (505, 1.4, 270), (580, 2.6, 300)):
    for y in range(top_y, 470):
        prog = (470 - y) / (470 - top_y)          # 0 at egg, 1 at top
        xc = int(base_x + 14 * math.sin((470 - y) * 0.022 + phase))
        wdt = int(7 + 9 * prog)
        fade = 0.32 * (1.0 - prog * 0.45)
        for x in range(xc - wdt, xc + wdt + 1):
            if 0 <= x < W:
                edge = 1.0 - abs(x - xc) / float(wdt + 1)
                _blend(x, y, 255, 250, 240, fade * edge)

# ---------------------------------------------------------------- vignette
# Subtle darkening toward the corners so the plate stays the hero.
ccx, ccy = 512, 512
for y in range(H):
    dy = y - ccy
    for x in range(W):
        dx = x - ccx
        d = math.sqrt(dx * dx + dy * dy)
        if d > 560:
            a = min(0.16, (d - 560) / 900.0)
            _blend(x, y, 40, 24, 12, a)

# ---------------------------------------------------------------- caption
# Tiny 5x7 bitmap font (only the glyphs the caption needs).
FONT = {
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    ",": [".....", ".....", ".....", ".....", ".....", ".##..", ".#..."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(text, x0, y0, scale, rgb):
    x = x0
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    for sy in range(scale):
                        row_fill(y0 + gy * scale + sy,
                                 x + gx * scale,
                                 x + gx * scale + scale - 1, rgb)
        x += 6 * scale


CAPTION = "ONE EGG, GOLDEN MORNING"
# Centre the caption on the napkin below the plate.
cw = len(CAPTION) * 6 * 3 - 3
draw_text(CAPTION, (W - cw) // 2, 872, 3, (90, 58, 30))

# ---------------------------------------------------------------- PNG out
def png_chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: None
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + png_chunk(b"IEND", b"")
    )
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote", path, len(png), "bytes")


if __name__ == "__main__":
    main()
