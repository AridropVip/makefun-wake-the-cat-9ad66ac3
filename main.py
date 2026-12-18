"""Deterministic make.fun entry: draws one caption-free image to /output/entry.png.

A frantic alarm clock (shaking bells, megaphone, sweat, motion lines) loses
to an orange cat asleep inside a soundproof bubble. No text, letters, digits,
or logos anywhere in the picture: the clock face has tick dots and hands only.

Pure Python standard library (math, struct, zlib): the scene is rasterised
from shapes at 2x and downscaled for smooth edges, then PNG-encoded by hand.
No dependencies, network, randomness, or secrets. For local testing only,
falls back to ./output/entry.png beside this file when /output is absent.
"""

import math
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2  # supersampling factor
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# Palette
NAVY = (38, 44, 74)
BROWN = (92, 48, 24)
CREAM = (255, 244, 214)
RED = (230, 57, 70)
DARKRED = (160, 32, 46)
GOLD = (255, 197, 61)
TEAL = (20, 160, 168)
DARKTEAL = (13, 110, 122)
ORANGE = (245, 154, 35)
DARKORANGE = (201, 106, 11)
LIGHTORANGE = (255, 183, 84)
PINK = (255, 143, 163)
BUBBLE = (110, 205, 245)
WHITE = (255, 255, 255)
PURPLE = (124, 92, 191)
LIGHTPURPLE = (158, 130, 219)


def span(y, x0, x1, color):
    """Fill one scanline; y and x are in 1024-space coordinates."""
    y = int(round(y * SS))
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(SW - 1, int(round(x1 * SS)))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        span(yy / SS, x0, x1, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    """Filled ellipse, optionally rotated (degrees). Scanline quadratic."""
    a, b = rx, ry
    th = math.radians(rot)
    ct, st = math.cos(th), math.sin(th)
    ext = math.sqrt((a * ct) ** 2 + (b * st) ** 2)
    exty = math.sqrt((a * st) ** 2 + (b * ct) ** 2)
    # ((dx*ct+dy*st)/a)^2 + ((-dx*st+dy*ct)/b)^2 <= 1  ->  A dx^2 + B dx + C <= 0
    A = (ct / a) ** 2 + (st / b) ** 2
    y = cy - exty
    while y <= cy + exty:
        dy = y - cy
        B = 2 * dy * ct * st * (1 / a ** 2 - 1 / b ** 2)
        C = (dy * st / a) ** 2 + (dy * ct / b) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc >= 0:
            root = math.sqrt(disc)
            span(y * SS / SS, cx + (-B - root) / (2 * A), cx + (-B + root) / (2 * A), color)
        y += 1 / SS


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    y = min(ys)
    n = len(points)
    while y <= max(ys):
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color)
        y += 1 / SS


def line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, r, start_deg, end_deg, width, color):
    """Thick arc; angles in degrees, 0 = east, increasing clockwise (screen)."""
    sweep = end_deg - start_deg
    steps = max(2, int(abs(sweep) / 3))
    prev = None
    for i in range(steps + 1):
        ang = math.radians(start_deg + sweep * i / steps)
        p = (cx + r * math.cos(ang), cy + r * math.sin(ang))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def ring(cx, cy, r, width, color):
    arc(cx, cy, r, 0, 360, width, color)


def star4(cx, cy, r, color):
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color)


def crescent(cx, cy, r, color):
    pts = []
    for deg in range(55, 306, 5):  # outer edge, opening to the right
        ang = math.radians(deg)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    for deg in range(305, 54, -5):  # inner edge, offset right
        ang = math.radians(deg)
        pts.append((cx + r * 0.45 + r * 0.82 * math.cos(ang),
                    cy + r * 0.82 * math.sin(ang)))
    polygon(pts, color)


def teardrop(cx, cy, r, color, tilt=0.0):
    circle(cx, cy, r, color)
    tip = (cx + math.sin(math.radians(tilt)) * r * 2.1,
           cy - math.cos(math.radians(tilt)) * r * 2.1)
    polygon([(cx - r * 0.85, cy - r * 0.2), (cx + r * 0.85, cy - r * 0.2), tip], color)


def draw_scene():
    # --- room: warm wall gradient + floor ---
    for y in range(0, 712, 4):
        t = y / 712
        c = tuple(int(a + (b - a) * t) for a, b in zip((255, 243, 214), (255, 205, 150)))
        rect(0, y, W, y + 4, c)
    rect(0, 712, W, H, (181, 101, 69))
    for y in (790, 872, 954):
        rect(0, y, W, y + 5, (156, 82, 54))
    for x in (150, 470, 800):
        rect(x, 712, x + 5, H, (166, 90, 60))

    # night sparkles in the wall corners (no text anywhere)
    crescent(948, 92, 42, GOLD)
    for (x, y, r) in [(852, 70, 16), (70, 84, 18), (150, 150, 12), (790, 150, 12)]:
        star4(x, y, r, (255, 214, 110))

    # --- rug + cushion under the cat ---
    ellipse(660, 878, 372, 104, PURPLE)
    ellipse(660, 872, 330, 88, LIGHTPURPLE)
    ellipse(672, 824, 302, 92, DARKTEAL)
    ellipse(672, 812, 282, 82, TEAL)

    # ============================ THE CAT (asleep) ============================
    # tail curling round the front, cream tip
    arc(700, 742, 238, 18, 168, 52, BROWN)
    arc(700, 742, 238, 18, 168, 42, ORANGE)
    for deg in (45, 80, 115, 148):
        ang = math.radians(deg)
        x, y = 700 + 238 * math.cos(ang), 742 + 238 * math.sin(ang)
        line(x - 14, y - 18, x + 14, y + 18, 13, DARKORANGE)
    circle(926, 818, 27, BROWN)
    circle(926, 818, 21, CREAM)

    # body
    ellipse(712, 706, 248, 158, BROWN, rot=-7)
    ellipse(712, 706, 238, 149, ORANGE, rot=-7)
    ellipse(726, 766, 172, 88, CREAM, rot=-7)
    for (x, y, r) in [(800, 618, 0), (866, 656, 24), (762, 600, -18)]:
        line(x - 30, y - 6, x + 30, y + 14 + r // 3, 16, DARKORANGE)

    # head (left side, facing the clock)
    polygon([(452, 566), (470, 452), (548, 522)], BROWN)      # left ear outline
    polygon([(462, 556), (478, 478), (532, 526)], ORANGE)
    polygon([(478, 540), (486, 496), (516, 528)], PINK)
    polygon([(600, 512), (668, 440), (686, 552)], BROWN)      # right ear outline
    polygon([(610, 514), (660, 464), (674, 542)], ORANGE)
    polygon([(626, 512), (654, 482), (660, 530)], PINK)
    circle(562, 628, 130, BROWN)
    circle(562, 628, 121, ORANGE)
    ellipse(520, 682, 74, 54, CREAM)                           # muzzle
    for dx in (-46, 0, 46):                                    # forehead stripes
        line(562 + dx, 522, 562 + dx, 556, 13, DARKORANGE)
    # blissfully closed eyes (happy downward curves)
    arc(500, 616, 30, 15, 165, 11, BROWN)
    arc(606, 616, 30, 15, 165, 11, BROWN)
    # nose + tiny contented mouth
    ellipse(520, 662, 17, 12, PINK)
    arc(502, 676, 18, 10, 150, 7, BROWN)
    arc(538, 676, 18, 30, 170, 7, BROWN)
    # whiskers
    for (x2, y2) in [(408, 646), (414, 682), (436, 714)]:
        line(486, 668, x2, y2, 6, (255, 255, 255))
    for (x2, y2) in [(656, 650), (650, 686)]:
        line(566, 668, x2, y2, 6, (255, 255, 255))
    # paw pressed over one ear: not hearing a thing
    ellipse(648, 540, 64, 40, BROWN, rot=28)
    ellipse(648, 540, 56, 33, ORANGE, rot=28)
    ellipse(680, 520, 21, 15, CREAM, rot=28)
    for dx in (-16, 2, 20):
        line(676 + dx, 506, 682 + dx, 528, 6, DARKORANGE)
    # tucked front paw
    ellipse(606, 806, 66, 34, BROWN, rot=-10)
    ellipse(606, 806, 58, 27, ORANGE, rot=-10)
    for dx in (-24, 0, 24):
        line(606 + dx, 788, 606 + dx, 808, 6, DARKORANGE)

    # sleep bubbles drifting from the nose + a small moon inside the bubble
    for (x, y, r) in [(438, 622, 12), (410, 578, 17), (438, 522, 23)]:
        ring(x, y, r, 6, BUBBLE)
        circle(x - r * 0.35, y - r * 0.35, max(3, r * 0.22), WHITE)
    crescent(862, 452, 34, GOLD)
    star4(788, 420, 15, (255, 214, 110))

    # ===================== SOUNDPROOF BUBBLE around cat =====================
    arc(678, 630, 322, 0, 360, 13, BUBBLE)
    arc(678, 630, 322, 196, 252, 18, WHITE)     # glossy highlight, upper left
    arc(678, 630, 300, 300, 344, 9, (190, 235, 252))

    # ========================= THE ALARM CLOCK =========================
    # skid / motion lines behind it
    for (y, x0, x1) in [(470, 18, 92), (560, 8, 86), (650, 22, 96)]:
        line(x0, y, x1, y, 13, (214, 150, 96))
    line(96, 918, 300, 918, 10, (140, 72, 46))  # skid mark

    # legs: one planted, one kicked back mid-sprint
    line(196, 688, 168, 806, 30, NAVY)
    line(168, 806, 150, 884, 28, NAVY)
    ellipse(168, 902, 58, 26, NAVY)             # shoe
    ellipse(168, 892, 58, 22, RED)
    line(262, 682, 340, 760, 30, NAVY)
    line(340, 760, 300, 852, 28, NAVY)
    ellipse(322, 872, 56, 25, NAVY)
    ellipse(322, 862, 56, 21, RED)

    # left arm flung up, drumstick whacking its own bell
    line(120, 560, 52, 452, 28, NAVY)
    circle(50, 446, 24, NAVY)
    line(50, 446, 118, 352, 13, BROWN)
    circle(124, 344, 19, CREAM)

    # bells (gold, shaking) + hammer
    for (cx, cy, rot) in [(118, 372, -24), (322, 372, 24)]:
        ellipse(cx, cy, 66, 50, BROWN, rot=rot)
        ellipse(cx, cy, 58, 43, GOLD, rot=rot)
        ellipse(cx - 16, cy - 16, 20, 12, (255, 230, 150), rot=rot)
    line(220, 408, 220, 344, 14, NAVY)
    circle(220, 332, 22, NAVY)
    circle(220, 332, 15, RED)
    for (cx, start, end) in [(96, 150, 235), (344, -55, 30)]:  # bell shake arcs
        arc(cx, 372, 88, start, end, 10, NAVY)
        arc(cx, 372, 112, start + 12, end - 12, 8, (214, 150, 96))

    # body + face (tick dots and hands only -- no digits)
    circle(220, 560, 162, NAVY)
    circle(220, 560, 152, RED)
    circle(220, 560, 122, NAVY)
    circle(220, 560, 114, CREAM)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        circle(220 + 96 * math.cos(ang), 560 + 96 * math.sin(ang),
               8 if i % 3 == 0 else 5, NAVY)
    # bulging eyes staring at the cat
    for cx in (176, 264):
        ellipse(cx, 516, 30, 36, NAVY)
        ellipse(cx, 516, 25, 31, WHITE)
        circle(cx + 11, 522, 11, NAVY)
        circle(cx + 15, 517, 4, WHITE)
    line(146, 470, 196, 486, 11, NAVY)          # strained brows
    line(294, 470, 244, 486, 11, NAVY)
    # clock hands like a frantic moustache under the eyes
    line(220, 566, 220, 520, 11, NAVY)
    line(220, 566, 268, 592, 11, NAVY)
    circle(220, 566, 11, RED)
    # wide-open shouting mouth
    ellipse(220, 632, 42, 34, NAVY)
    ellipse(220, 632, 36, 28, DARKRED)
    ellipse(220, 648, 24, 13, PINK)

    # sweat flying off
    teardrop(84, 300, 15, BUBBLE, tilt=-32)
    teardrop(366, 292, 13, BUBBLE, tilt=34)
    teardrop(402, 392, 11, BUBBLE, tilt=48)
    teardrop(46, 410, 11, BUBBLE, tilt=-48)

    # right arm + megaphone pressed toward the bubble
    line(348, 612, 398, 512, 28, NAVY)
    polygon([(382, 448), (382, 540), (490, 584), (490, 404)], NAVY)   # cone outline
    polygon([(390, 458), (390, 530), (480, 570), (480, 418)], TEAL)
    ellipse(486, 494, 26, 84, NAVY)                                    # rim
    ellipse(486, 494, 19, 76, WHITE)
    ellipse(486, 494, 11, 58, DARKTEAL)
    rect(370, 480, 394, 514, NAVY)                                     # handle block
    circle(392, 498, 22, NAVY)                                         # hand

    # sound waves slamming into the bubble and bouncing off
    for r in (36, 64, 92):
        arc(486, 494, r, -50, 50, 11, NAVY)
    star4(606, 404, 24, GOLD)                   # impact bursts on the bubble
    star4(420, 742, 20, GOLD)
    arc(560, 392, 58, -140, -88, 10, TEAL)      # deflected wave, bouncing up
    arc(430, 700, 54, 96, 148, 10, TEAL)        # deflected wave, bouncing down

    # fallen drum it already tried, bottom left
    ellipse(118, 962, 74, 30, NAVY)
    ellipse(118, 952, 74, 30, TEAL)
    ellipse(118, 946, 62, 23, CREAM)
    line(196, 986, 258, 950, 10, BROWN)
    circle(262, 947, 13, CREAM)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = r0 + SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) // 4
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) // 4
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main() -> None:
    draw_scene()
    data = png_bytes(downscale())
    output_dir = Path("/output")
    if not output_dir.is_dir():
        output_dir = Path(__file__).resolve().parent / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
