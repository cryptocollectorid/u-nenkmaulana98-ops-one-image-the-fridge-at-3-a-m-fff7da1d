#!/usr/bin/env python3
"""The Fridge at 3 A.M. — a single 1024x1024 PNG, stdlib only.

Scene: inside a dark fridge under a warm bulb, the leftovers hold a secret
meeting around a plate-table over the last cookie. A milk carton stands
guard, watching the crack of door light, while a cake with a slice missing
wears an innocent halo and hides a fork behind its back. A wall clock
reads exactly three. No words anywhere in the image.

Everything is drawn with a tiny scanline rasterizer into a pixel buffer
(rendered at 2x and box-downsampled for smooth edges), then encoded as a
PNG with zlib/struct. No third-party packages, no network.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = H = SIZE * SS    # internal buffer dimensions

# ---------------------------------------------------------------- palette
NAVY_DARK = (7, 17, 32)
FRIDGE_OUT = (22, 50, 79)
FRIDGE_IN = (13, 33, 56)
FRIDGE_IN_2 = (16, 40, 66)
SHELF = (61, 106, 146)
SHELF_TOP = (159, 208, 238)
SHADOW = (9, 24, 42)
OUTLINE = (6, 20, 36)
GLOW_1 = (30, 47, 66)
GLOW_2 = (56, 59, 63)
GLOW_3 = (106, 93, 66)
BULB = (255, 233, 168)
DOOR_LIGHT = (255, 217, 138)
CREAM = (247, 243, 232)
CREAM_SHADE = (232, 223, 202)
COOKIE = (196, 132, 74)
COOKIE_DARK = (110, 66, 34)
PICKLE = (88, 179, 104)
PICKLE_LIGHT = (139, 214, 148)
SAUSAGE = (181, 82, 66)
SAUSAGE_LIGHT = (214, 120, 100)
CHEESE = (255, 201, 60)
CHEESE_DARK = (232, 158, 32)
KETCHUP = (217, 58, 43)
EGG_WHITE = (250, 248, 240)
YOLK = (255, 166, 43)
CARROT = (245, 124, 42)
LEAF = (74, 178, 96)
CAKE = (242, 139, 180)
CAKE_FROST = (255, 241, 246)
CHERRY = (214, 40, 57)
MILK = (244, 248, 255)
MILK_BLUE = (64, 132, 214)
GOLD = (255, 205, 66)
STEEL = (190, 205, 218)
BROWN = (122, 82, 52)

buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    """Fill one horizontal span (internal coords) with a solid color."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    buf[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rounded_rect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, int(nodes[i]), int(nodes[i + 1]), color)


def thick_line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, r, start_deg, end_deg, width, color):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def ellipse_outline(cx, cy, rx, ry, width, color):
    steps = 72
    prev = None
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def eyes(x1, x2, y, look_x, look_y, r=14):
    for x in (x1, x2):
        circle(x, y, r, (255, 255, 255))
        circle(x + look_x, y + look_y, r * 0.48, OUTLINE)
        circle(x + look_x - 2, y + look_y - 3, r * 0.16, (255, 255, 255))


def smile(cx, cy, r, width=7, color=OUTLINE):
    arc(cx, cy, r, 25, 155, width, color)


def arm(x1, y1, x2, y2, color, width=15):
    thick_line(x1, y1, x2, y2, width + 7, OUTLINE)
    thick_line(x1, y1, x2, y2, width, color)
    circle(x2, y2, width * 0.72, OUTLINE)
    circle(x2, y2, width * 0.55, color)


def feet(x1, x2, y):
    for x in (x1, x2):
        ellipse(x, y, 30, 13, OUTLINE)


# ------------------------------------------------------------------- scene
def draw():
    # Room / fridge shell
    rect(0, 0, SIZE, SIZE, NAVY_DARK)
    rounded_rect(48, 36, 928, 952, 40, FRIDGE_OUT)
    rounded_rect(78, 64, 868, 896, 30, FRIDGE_IN)
    rounded_rect(78, 64, 868, 300, 30, FRIDGE_IN_2)
    rect(78, 300, 868, 64, FRIDGE_IN_2)

    # Warm bulb glow (flat concentric rings) + door-light wedge
    circle(545, 150, 245, GLOW_1)
    circle(545, 150, 170, GLOW_2)
    circle(545, 150, 105, GLOW_3)
    polygon([(918, 64), (946, 64), (946, 960), (700, 960)], (26, 48, 72))

    # Shelves
    for shelf_y in (318, 862):
        rect(96, shelf_y, 824, 18, SHELF)
        rect(96, shelf_y, 824, 6, SHELF_TOP)
    rect(96, 336, 824, 10, SHADOW)

    # Condensation dots on the back wall
    for x, y, r in ((140, 430, 7), (880, 420, 6), (150, 760, 6),
                    (872, 760, 7), (470, 400, 5), (640, 392, 5)):
        circle(x, y, r, (70, 110, 150))

    # ------------------------------------------------ clock: exactly 3:00
    circle(428, 152, 50, OUTLINE)
    circle(428, 152, 43, CREAM)
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        circle(428 + 33 * math.cos(a), 152 + 33 * math.sin(a), 4, OUTLINE)
    thick_line(428, 152, 428, 118, 9, OUTLINE)    # minute hand up
    thick_line(428, 152, 458, 152, 11, OUTLINE)   # hour hand on three
    circle(428, 152, 7, CHERRY)

    # ------------------------------------------------ bulb
    rect(518, 64, 54, 36, (90, 105, 125))
    rect(518, 88, 54, 8, (60, 74, 92))
    circle(545, 142, 42, BULB)
    circle(532, 128, 13, (255, 250, 225))

    # ------------------------------------------------ cake (top-left shelf)
    # Fork hidden behind its back, tines peeking out
    for dx in (-13, 0, 13):
        thick_line(356 + dx, 196, 356 + dx, 248, 7, STEEL)
    thick_line(343, 246, 369, 246, 8, STEEL)
    thick_line(356, 246, 356, 330, 9, STEEL)
    # Halo of innocence
    ellipse_outline(248, 152, 74, 19, 11, GOLD)
    # Plate + body
    ellipse(248, 320, 138, 17, OUTLINE)
    ellipse(248, 316, 132, 15, CREAM)
    rounded_rect(142, 208, 212, 110, 20, OUTLINE)
    rounded_rect(150, 214, 196, 100, 16, CAKE)
    rounded_rect(150, 214, 196, 44, 16, CAKE_FROST)
    for x in (178, 222, 268, 314):
        circle(x, 256, 15, CAKE_FROST)
    # The missing slice: a wedge cut clean out of the right side
    polygon([(248, 264), (350, 216), (350, 314)], FRIDGE_IN_2)
    polygon([(248, 264), (350, 216), (338, 216), (252, 258)], (255, 227, 179))
    polygon([(248, 264), (350, 314), (338, 314), (252, 270)], (255, 227, 179))
    # Cherry + guilty-innocent face, eyes sliding away
    thick_line(196, 196, 212, 172, 6, BROWN)
    circle(192, 204, 19, CHERRY)
    circle(185, 197, 6, (255, 170, 180))
    eyes(196, 232, 282, -6, -5, r=13)
    circle(214, 304, 7, OUTLINE)  # small whistling "o"

    # ------------------------------------------------ milk carton on guard
    # Spoon held upright like a spear
    thick_line(868, 238, 868, 322, 10, STEEL)
    ellipse(868, 208, 17, 32, OUTLINE)
    ellipse(868, 208, 12, 26, STEEL)
    # Carton body + gable
    polygon([(724, 196), (756, 146), (806, 146), (838, 196)], OUTLINE)
    polygon([(732, 196), (760, 154), (802, 154), (830, 196)], MILK)
    polygon([(760, 154), (802, 154), (830, 196), (781, 196)], (205, 224, 245))
    rounded_rect(724, 192, 114, 130, 10, OUTLINE)
    rounded_rect(732, 198, 98, 118, 8, MILK)
    rect(732, 262, 98, 54, MILK_BLUE)
    circle(781, 289, 17, (255, 255, 255))       # plain badge, no words
    circle(781, 289, 10, MILK_BLUE)
    # Stern face watching the door crack (to the right)
    eyes(762, 800, 228, 8, 0, r=14)
    thick_line(748, 206, 774, 214, 8, OUTLINE)  # angled brows
    thick_line(814, 206, 788, 214, 8, OUTLINE)
    thick_line(768, 250, 796, 250, 7, OUTLINE)  # flat serious mouth
    arm(836, 252, 862, 262, MILK, width=14)     # hand gripping the spoon

    # ------------------------------------------------ floor shadows
    ellipse(512, 856, 330, 30, SHADOW)
    ellipse(262, 858, 90, 16, SHADOW)
    ellipse(770, 858, 90, 16, SHADOW)

    # ------------------------------------------------ back-row characters
    # Sausage leaning in from back-left
    thick_line(352, 566, 448, 452, 92, OUTLINE)
    thick_line(352, 566, 448, 452, 78, SAUSAGE)
    thick_line(376, 540, 448, 458, 20, SAUSAGE_LIGHT)
    eyes(424, 458, 470, 6, 6, r=13)
    smile(442, 482, 17)
    arm(392, 540, 452, 606, SAUSAGE)

    # Cheese wedge leaning in from back-right, point toward the cookie
    polygon([(596, 548), (736, 438), (748, 586)], OUTLINE)
    polygon([(606, 544), (730, 452), (740, 576)], CHEESE)
    for x, y, r in ((688, 512, 17), (716, 548, 12), (656, 540, 10)):
        circle(x, y, r, CHEESE_DARK)
    eyes(692, 724, 486, -6, 6, r=13)
    smile(708, 498, 16)
    arm(668, 556, 590, 606, CHEESE)

    # ------------------------------------------------ pickle (left)
    rounded_rect(196, 560, 40, 190, 14, BROWN)          # chair back
    rounded_rect(210, 492, 104, 268, 52, OUTLINE)
    rounded_rect(218, 500, 88, 252, 44, PICKLE)
    for x, y in ((240, 560), (282, 610), (238, 668), (284, 716)):
        circle(x, y, 9, PICKLE_LIGHT)
    eyes(244, 280, 556, 6, 5, r=14)
    smile(262, 570, 19)
    feet(238, 292, 860)

    # ------------------------------------------------ ketchup bottle (right)
    rounded_rect(816, 560, 40, 190, 14, BROWN)          # chair back
    polygon([(742, 512), (806, 512), (820, 560), (728, 560)], OUTLINE)
    polygon([(750, 516), (798, 516), (810, 556), (738, 556)], KETCHUP)
    rounded_rect(750, 472, 48, 46, 8, OUTLINE)
    rounded_rect(756, 478, 36, 36, 6, GOLD)
    rounded_rect(720, 552, 108, 208, 30, OUTLINE)
    rounded_rect(728, 560, 92, 194, 24, KETCHUP)
    rounded_rect(742, 652, 64, 84, 10, CREAM)           # label, no words
    circle(774, 688, 19, CHERRY)                        # tomato badge
    polygon([(762, 672), (786, 672), (774, 656)], LEAF)
    eyes(754, 792, 606, -6, 5, r=14)
    smile(773, 620, 18)
    feet(748, 802, 860)

    # ------------------------------------------------ the plate-table
    rect(490, 664, 44, 168, OUTLINE)
    rect(498, 664, 28, 168, CREAM_SHADE)
    ellipse(512, 842, 118, 25, OUTLINE)
    ellipse(512, 838, 110, 21, CREAM_SHADE)
    ellipse(512, 630, 222, 68, OUTLINE)
    ellipse(512, 624, 214, 62, CREAM)
    ellipse(512, 624, 168, 44, CREAM_SHADE)
    # The last cookie: agenda item number one
    circle(512, 612, 50, OUTLINE)
    circle(512, 612, 44, COOKIE)
    for x, y in ((488, 592), (528, 588), (500, 626), (536, 620), (514, 606)):
        circle(x, y, 8, COOKIE_DARK)
    # Crumbs scattered from earlier "meetings"
    for x, y in ((408, 640), (616, 646), (452, 656), (574, 656)):
        circle(x, y, 7, COOKIE)

    # Arms reaching in over the table edge
    arm(300, 640, 372, 652, PICKLE)
    arm(728, 648, 656, 656, KETCHUP)

    # ------------------------------------------------ egg (front-left)
    ellipse(332, 752, 86, 100, OUTLINE)
    ellipse(332, 752, 78, 92, EGG_WHITE)
    circle(332, 766, 46, OUTLINE)
    circle(332, 766, 41, YOLK)
    eyes(314, 350, 756, 3, -6, r=12)
    circle(332, 786, 9, OUTLINE)                        # amazed "o"
    arm(262, 742, 206, 676, EGG_WHITE, width=14)        # arms thrown up
    arm(402, 742, 452, 680, EGG_WHITE, width=14)
    feet(300, 366, 856)

    # ------------------------------------------------ carrot (front-right)
    for dx, tilt in ((-26, -18), (0, 0), (26, 18)):
        thick_line(686 + dx // 2, 692, 686 + dx + tilt, 618, 24, OUTLINE)
        thick_line(686 + dx // 2, 692, 686 + dx + tilt, 618, 16, LEAF)
    polygon([(628, 686), (744, 686), (686, 856)], OUTLINE)
    polygon([(638, 690), (734, 690), (686, 842)], CARROT)
    thick_line(658, 742, 702, 742, 9, (214, 96, 28))
    thick_line(672, 788, 704, 788, 9, (214, 96, 28))
    eyes(666, 704, 718, -5, -6, r=13)
    smile(685, 730, 17)
    arm(642, 752, 580, 702, CARROT, width=14)

    # ------------------------------------------------ door-light crack
    rect(928, 64, 18, 896, DOOR_LIGHT)
    rect(922, 64, 6, 896, (255, 240, 200))
    # Handle hint on the door edge
    rounded_rect(884, 430, 16, 150, 8, (90, 130, 170))


# ------------------------------------------------------------------ output
def downsample():
    """Box-downsample the 2x buffer to SIZE x SIZE RGB rows."""
    rows = []
    for y in range(SIZE):
        row = bytearray(SIZE * 3)
        base_a = (2 * y) * W * 3
        base_b = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i = (2 * x) * 3
            o = x * 3
            for c in range(3):
                row[o + c] = (buf[base_a + i + c] + buf[base_a + i + 3 + c]
                              + buf[base_b + i + c]
                              + buf[base_b + i + 3 + c]) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    rows = downsample()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, rows)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "entry.png")
        size = write_png(out, rows)
    print(f"wrote {out}: {SIZE}x{SIZE} PNG, {size} bytes")


if __name__ == "__main__":
    main()
