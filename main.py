"""DODO'S BOUNTY SHOP - a shopfront drawn by a pure-stdlib program.

The building is dodo herself: a giant black cat sitting on the pavement
at night, ears up, tail curled round the side, glowing eyes for upstairs
windows, a gold collar bell, display windows full of bounty coins and
trophies, and an arched door numbered No. 9.  Rendered at 2x and box
down-sampled to 600x800 for smooth edges; deterministic, no fonts, no
third-party code - just a tiny rasteriser and a hand-drawn 5x7 font.
"""
import math
import os
import struct
import zlib

W, H, SS = 600, 800, 2
PW, PH = W * SS, H * SS
px = bytearray(PW * PH * 3)

# palette
INK = (24, 18, 38)
CAT = (38, 34, 58)
CAT2 = (54, 48, 80)
CREAM = (255, 241, 205)
GOLD = (255, 190, 60)
GOLD2 = (255, 214, 110)
PINK = (255, 105, 150)
MAGENTA = (214, 48, 110)
TEAL = (20, 178, 170)
TEAL_D = (12, 110, 116)
RED = (226, 62, 72)
AMBER = (255, 176, 66)
WHITE = (255, 255, 255)


def put(x, y, c):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def rect(x, y, w, h, c):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    row = bytes(c) * max(w, 0)
    for yy in range(max(y, 0), min(y + h, PH)):
        i = (yy * PW + max(x, 0)) * 3
        px[i:i + len(row)] = row[:max(0, min(len(row), (PW - max(x, 0)) * 3))]


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int(cx - dx), int(cx + dx)
        row = bytes(c) * (x1 - x0 + 1)
        if 0 <= yy < PH:
            i = (yy * PW + max(x0, 0)) * 3
            px[i:i + len(row)] = row


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, r, thick, c):
    steps = max(24, int(r * 4))
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), thick / 2, c)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = int(xs[i]), int(xs[i + 1])
            if 0 <= yy < PH and x1 >= x0:
                row = bytes(c) * (x1 - x0 + 1)
                j = (yy * PW + max(x0, 0)) * 3
                px[j:j + len(row)] = row


def line(x1, y1, x2, y2, thick, c):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(n + 1):
        t = i / n
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def arc(cx, cy, rx, ry, a0, a1, thick, c):
    n = 90
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), thick / 2, c)


# ---- hand-drawn 5x7 font (only the glyphs the shop needs) ----
FONT = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'B': "####./#...#/#...#/####./#...#/#...#/####.",
    'C': ".####/#..../#..../#..../#..../#..../.####",
    'D': "####./#...#/#...#/#...#/#...#/#...#/####.",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': "#####/..#../..#../..#../..#../..#../#####",
    'L': "#..../#..../#..../#..../#..../#..../#####",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    'U': "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    'W': "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    'Y': "#...#/#...#/.#.#./..#../..#../..#../..#..",
    '9': ".###./#...#/#...#/.####/....#/....#/.###.",
    "'": "..#../..#../.#.../...../...../...../.....",
    '.': "...../...../...../...../...../.##../.##..",
    '!': "..#../..#../..#../..#../..#../...../..#..",
    ' ': "...../...../...../...../...../...../.....",
}


def text(s, cx, y, scale, c, bold=True):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch].split('/')
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '#':
                    rect(x + gx * scale, y + gy * scale, scale + (1 if bold else 0),
                         scale + (1 if bold else 0), c)
        x += 6 * scale
    return w


def coin(cx, cy, r):
    circle(cx, cy, r, (196, 128, 20))
    circle(cx, cy - 1, r - 2, GOLD)
    circle(cx, cy - 1, r - 6, GOLD2)
    # star punch
    for a in range(5):
        ang = -math.pi / 2 + a * 2 * math.pi / 5
        line(cx, cy - 1, cx + (r - 8) * math.cos(ang),
             cy - 1 + (r - 8) * math.sin(ang), 3, (196, 128, 20))


def trophy(cx, cy, s):
    poly([(cx - 18 * s, cy), (cx + 18 * s, cy), (cx + 12 * s, cy + 26 * s),
          (cx - 12 * s, cy + 26 * s)], GOLD)
    arc(cx - 20 * s, cy + 10 * s, 9 * s, 11 * s, math.pi * 0.5, math.pi * 1.5, 5 * s, GOLD)
    arc(cx + 20 * s, cy + 10 * s, 9 * s, 11 * s, -math.pi * 0.5, math.pi * 0.5, 5 * s, GOLD)
    rect(cx - 4 * s, cy + 26 * s, 8 * s, 10 * s, GOLD)
    rect(cx - 14 * s, cy + 36 * s, 28 * s, 6 * s, (196, 128, 20))
    circle(cx, cy + 12 * s, 6 * s, MAGENTA)


def draw():
    # ---- night sky ----
    for yy in range(PH):
        t = yy / PH
        c = (int(18 + 40 * t), int(16 + 26 * t), int(62 + 52 * t))
        row = bytes(c) * PW
        px[yy * PW * 3:(yy + 1) * PW * 3] = row
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 640
        r = 1.2 + (seed % 3) * 0.7
        circle(x, y, r, (255, 244, 190) if seed % 4 else WHITE)
    # crescent moon, top right
    circle(512, 74, 34, (255, 236, 170))
    circle(530, 62, 30, (26, 22, 74))
    circle(492, 60, 4, WHITE)

    # ---- pavement ----
    rect(0, 688, W, 112, (74, 66, 104))
    rect(0, 688, W, 8, (112, 100, 146))
    for i, x in enumerate(range(-40, W + 60, 96)):
        line(x, 800, x + 34, 696, 4, (52, 46, 78))
    line(0, 742, W, 742, 4, (52, 46, 78))
    ellipse(300, 712, 238, 26, (40, 34, 66))  # building shadow

    # ---- tail: curls up the right side, gold tip ----
    arc(438, 560, 86, 150, -0.4, 2.5, 40, INK)
    arc(438, 560, 86, 150, -0.4, 2.5, 30, CAT)
    circle(510, 492, 23, INK)
    circle(510, 492, 17, GOLD)
    circle(504, 486, 5, GOLD2)

    # ---- body of the cat-building ----
    poly([(128, 700), (142, 470), (176, 330), (424, 330), (458, 470),
          (472, 700)], INK)
    poly([(140, 700), (152, 472), (184, 342), (416, 342), (448, 472),
          (460, 700)], CAT)
    # haunches / paws
    ellipse(150, 668, 58, 42, INK)
    ellipse(450, 668, 58, 42, INK)
    ellipse(150, 664, 50, 36, CAT2)
    ellipse(450, 664, 50, 36, CAT2)
    for sx in (-1, 1):
        for k in (-16, 0, 16):
            line(300 + sx * 150 + k, 686, 300 + sx * 150 + k, 700, 4, INK)

    # ---- head ----
    poly([(196, 196), (176, 66), (262, 128)], INK)          # left ear
    poly([(404, 196), (424, 66), (338, 128)], INK)          # right ear
    poly([(204, 178), (192, 92), (250, 132)], PINK)
    poly([(396, 178), (408, 92), (350, 132)], PINK)
    ellipse(300, 238, 138, 112, INK)
    ellipse(300, 236, 128, 103, CAT)
    # forehead tuft
    poly([(282, 140), (300, 108), (306, 140), (322, 112), (326, 144),
          (300, 130)], CAT)
    # glowing eye-windows
    for cx in (244, 356):
        circle(cx, 228, 37, INK)
        circle(cx, 228, 32, AMBER)
        circle(cx, 228, 24, (255, 205, 92))
        ellipse(cx, 228, 7, 20, INK)                        # pupil slit
        circle(cx - 10, 214, 6, WHITE)
        line(cx - 32, 228, cx + 32, 228, 4, (150, 84, 20))  # window bar
    # nose + mouth + whiskers
    poly([(286, 282), (314, 282), (300, 298)], PINK)
    arc(286, 296, 15, 11, 0.15, math.pi * 0.95, 4, CREAM)
    arc(314, 296, 15, 11, 0.05, math.pi * 0.85, 4, CREAM)
    for sx in (-1, 1):
        for dy, tilt in ((-8, -14), (4, 0), (16, 14)):
            line(300 + sx * 34, 288 + dy, 300 + sx * 128, 288 + dy + tilt,
                 3.5, (235, 230, 255))
    # cheeks
    ellipse(208, 282, 20, 12, (120, 70, 110))
    ellipse(392, 282, 20, 12, (120, 70, 110))

    # ---- collar + bell ----
    arc(300, 322, 104, 40, 0.25, math.pi - 0.25, 17, MAGENTA)
    circle(300, 366, 21, INK)
    circle(300, 365, 17, GOLD)
    line(286, 372, 314, 372, 4, (150, 84, 20))
    circle(300, 378, 4, (150, 84, 20))

    # ---- the sign ----
    rrect(112, 392, 376, 112, 22, INK)
    rrect(120, 400, 360, 96, 17, CREAM)
    rrect(128, 408, 344, 80, 13, (255, 226, 150))
    for cx in (140, 460):
        circle(cx, 420, 5, GOLD)
        circle(cx, 476, 5, GOLD)
    text("DODO'S", 300, 412, 6, MAGENTA)
    text("BOUNTY SHOP", 300, 458, 4.6, INK)

    # ---- striped awning ----
    for i in range(10):
        x = 128 + i * 34.4
        c = MAGENTA if i % 2 == 0 else CREAM
        poly([(x, 512), (x + 34.4, 512), (x + 38, 544), (x - 4, 544)], c)
        circle(x + 17, 544, 17, c)
    rect(124, 506, 352, 10, INK)

    # ---- display windows ----
    for cx in (196, 404):
        rrect(cx - 62, 556, 124, 118, 14, INK)
        rrect(cx - 54, 564, 108, 102, 10, (255, 214, 130))
        rrect(cx - 54, 564, 108, 40, 10, (255, 232, 170))
    # left window: coin pile + trophy
    coin(166, 644, 22)
    coin(208, 648, 25)
    coin(188, 622, 19)
    trophy(196, 570, 1.0)
    # right window: prize ribbons + coins
    for cx, c in ((372, RED), (404, TEAL), (436, MAGENTA)):
        poly([(cx - 11, 606), (cx - 2, 606), (cx - 9, 642), (cx - 18, 628)], c)
        poly([(cx + 2, 606), (cx + 11, 606), (cx + 18, 628), (cx + 9, 642)], c)
        circle(cx, 594, 19, c)
        circle(cx, 594, 12, GOLD2)
        circle(cx, 594, 6, c)
    coin(380, 652, 17)
    coin(426, 652, 19)

    # ---- arched door, centre, with its number ----
    poly([(258, 700), (258, 592), (300, 556), (342, 592), (342, 700)], INK)
    poly([(266, 700), (266, 596), (300, 566), (334, 596), (334, 700)], RED)
    poly([(276, 700), (276, 604), (300, 582), (324, 604), (324, 700)],
         (244, 92, 92))
    circle(300, 618, 17, INK)          # round door window
    circle(300, 618, 13, (255, 226, 150))
    line(287, 618, 313, 618, 3, INK)
    line(300, 605, 300, 631, 3, INK)
    circle(326, 688, 6, GOLD)          # knob
    # number plaque on the door itself, big and clear, gold-rimmed so
    # the shop number pops against the red door at thumbnail size
    rrect(256, 642, 88, 40, 10, INK)
    rrect(259, 645, 82, 34, 9, GOLD)
    rrect(262, 648, 76, 28, 7, TEAL)
    text("NO.9", 300, 652, 3.0, WHITE)
    # step + paw prints + spilled coins on the pavement
    rrect(248, 698, 104, 14, 6, (140, 128, 176))
    coin(120, 736, 16)
    coin(156, 752, 12)
    coin(486, 744, 14)
    for cx, cy in ((212, 748), (252, 768), (356, 756)):
        ellipse(cx, cy, 11, 8, (52, 46, 78))
        for dx in (-10, 0, 10):
            circle(cx + dx, cy - 11, 4, (52, 46, 78))

    # ---- tagline board on the pavement ----
    poly([(404, 792), (420, 716), (548, 716), (564, 792)], INK)
    poly([(412, 788), (426, 724), (542, 724), (556, 788)], CREAM)
    text("WE HUNT", 484, 732, 2, MAGENTA)
    text("BOUNTIES", 484, 750, 2, INK)
    text("ALL NIGHT!", 484, 768, 2, TEAL_D)

    # ---- lamp posts ----
    for cx in (52, 548):
        rect(cx - 4, 560, 8, 150, INK)
        circle(cx, 540, 30, (255, 190, 80))
        circle(cx, 540, 21, (255, 224, 150))
        poly([(cx - 22, 522), (cx + 22, 522), (cx, 496)], INK)
        rrect(cx - 14, 700, 28, 12, 5, INK)


def write_png(path):
    # box down-sample SSxSS -> 600x800
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * PW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            j = (y * W + x) * 3
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    raw = b''.join(b'\x00' + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, 'entry.png')
    size = write_png(dst)
    print(f'wrote {dst} ({size} bytes, {W}x{H})')


if __name__ == '__main__':
    main()
