"""A tiny flour-dusted robot proudly presents a hilariously lopsided loaf.

Pure-stdlib renderer: shapes are rasterised at 2x and box-downscaled to a
1024x1024 PNG, so the picture is identical on every run and needs no
third-party packages in the grader sandbox.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
N = 1024                   # final picture is N x N
W = N * S
rows = [bytearray(W * 3) for _ in range(W)]


def _span(y, x0, x1, col, alpha):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(W - 1, int(round(x1)))
    if x1 < x0:
        return
    row = rows[y]
    r, g, b = col
    if alpha >= 255:
        seg = bytes((r, g, b)) * (x1 - x0 + 1)
        row[x0 * 3:(x1 + 1) * 3] = seg
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = int(row[i] * ia + r * a)
            row[i + 1] = int(row[i + 1] * ia + g * a)
            row[i + 2] = int(row[i + 2] * ia + b * a)


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for yy in range(y0, y1 + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * S, (cx + dx) * S, col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * S), int(max(ys) * S)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / S
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * S, xs[i + 1] * S, col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def curve(pts, width, col, alpha=255):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, col, alpha)


def bez(p0, p1, p2, steps=24):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def heart(cx, cy, size, col, alpha=255):
    pts = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16, cy - y * size / 16))
    poly(pts, col, alpha)


def star(cx, cy, r, col, alpha=255):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col, alpha)


# palette
INK = (58, 44, 52)
CREAM = (255, 243, 219)
WALL_TOP = (255, 214, 165)
WALL_BOT = (255, 183, 140)
TEAL = (43, 140, 150)
TEAL_D = (27, 99, 112)
MINT = (168, 230, 207)
CORAL = (244, 96, 84)
CORAL_D = (205, 62, 58)
GOLD = (250, 183, 66)
BREAD = (222, 144, 62)
BREAD_D = (176, 96, 38)
BREAD_L = (246, 190, 104)
WOOD = (146, 90, 56)
WOOD_D = (112, 64, 40)
WHITE = (255, 252, 245)
PINK = (255, 158, 158)


def background():
    for yy in range(W):
        t = yy / W
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        _span(yy, 0, W - 1, col, 255)
    # soft sun glow behind the hero
    for r in range(470, 120, -70):
        ellipse(512, 430, r, r * 0.92, (255, 236, 190), 42)
    # bunting across the top
    cols = [CORAL, TEAL, GOLD, PINK, MINT]
    for i in range(9):
        x = 40 + i * 112
        sag = 26 * math.sin(i / 8 * math.pi)
        poly([(x, 6 + sag), (x + 86, 14 + sag), (x + 43, 92 + sag)],
             cols[i % len(cols)])
    curve([(0, 4), (256, 34), (512, 40), (768, 34), (1024, 4)], 5, INK, 120)
    # arched window, left
    rrect(52, 150, 218, 330, 100, TEAL_D)
    rrect(70, 168, 182, 294, 84, (190, 235, 240))
    circle(150, 250, 42, GOLD)
    ellipse(122, 404, 52, 30, (140, 205, 160))
    ellipse(206, 420, 44, 26, (110, 190, 140))
    rect(152, 168, 12, 294, TEAL_D)
    rect(70, 306, 182, 12, TEAL_D)
    # shelf with jars, right
    rect(770, 300, 220, 16, WOOD)
    rect(770, 452, 220, 16, WOOD)
    for x, col, h in ((792, CORAL, 74), (852, TEAL, 92), (916, GOLD, 66)):
        rrect(x, 300 - h, 46, h, 10, col)
        rect(x + 6, 292 - h, 34, 12, INK)
        ellipse(x + 23, 300 - h / 2, 13, 18, WHITE, 90)
    for x, col in ((800, MINT), (866, PINK), (928, CREAM)):
        rrect(x, 392, 44, 60, 10, col)
        rect(x + 5, 384, 34, 12, WOOD_D)
    # hanging ladle + whisk
    line(806, 120, 806, 196, 7, INK)
    ellipse(806, 222, 26, 34, (196, 205, 214))
    ellipse(806, 222, 17, 24, (160, 172, 184))
    line(892, 120, 892, 180, 7, INK)
    for dx in (-26, -9, 9, 26):
        curve(bez((892, 180), (892 + dx, 232), (892, 272)), 5,
              (170, 180, 192))
    # counter
    rect(0, 806, 1024, 218, WOOD)
    rect(0, 806, 1024, 20, (176, 116, 72))
    for i in range(6):
        rect(0, 856 + i * 30, 1024, 4, WOOD_D, 110)
    for x in (120, 430, 760):
        ellipse(x, 920, 90, 10, WOOD_D, 70)
    # cabinet doors under the counter
    for x in (56, 300, 544, 788):
        rrect(x, 884, 196, 112, 14, TEAL_D, 150)
        rrect(x + 16, 898, 164, 84, 10, TEAL, 130)
        circle(x + 98, 906, 9, GOLD)


def oven_and_cat():
    # little oven, bottom right, glowing with pride
    rrect(756, 600, 232, 214, 26, TEAL_D)
    rrect(776, 622, 192, 128, 20, (70, 48, 58))
    rrect(790, 636, 164, 100, 16, (255, 150, 64))
    ellipse(872, 712, 66, 26, (255, 205, 110))
    ellipse(872, 696, 52, 30, BREAD)                       # next loaf inside
    curve(bez((838, 688), (872, 672), (906, 688)), 8, (255, 232, 190))
    for x in (816, 872, 928):                              # little flames
        poly([(x - 11, 732), (x, 706), (x + 11, 732)], GOLD)
    for x in (800, 852, 904):
        circle(x, 772, 15, GOLD)
        circle(x, 772, 6, INK)
    line(790, 612, 954, 612, 10, (196, 205, 214))
    # cat sitting on the counter, left, staring up at the loaf
    ellipse(168, 812, 86, 16, (90, 50, 30), 90)          # shadow
    ellipse(168, 748, 62, 66, (250, 170, 92))              # body
    ellipse(168, 772, 34, 40, CREAM)                       # belly
    circle(168, 664, 52, (250, 170, 92))                   # head
    poly([(128, 632), (120, 578), (160, 612)], (250, 170, 92))
    poly([(208, 632), (216, 578), (176, 612)], (250, 170, 92))
    poly([(132, 622), (128, 594), (150, 612)], PINK)
    poly([(204, 622), (208, 594), (186, 612)], PINK)
    for dx in (-20, 20):                                   # wide eyes, up
        circle(168 + dx, 656, 13, WHITE)
        circle(168 + dx + 4, 650, 7, INK)
        circle(168 + dx + 6, 647, 2.5, WHITE)
    poly([(160, 678), (176, 678), (168, 688)], CORAL_D)   # nose
    curve(bez((168, 688), (160, 696), (150, 692)), 4, INK)
    curve(bez((168, 688), (176, 696), (186, 692)), 4, INK)
    for sgn in (-1, 1):                                    # whiskers
        for dy in (-6, 4):
            line(168 + sgn * 30, 680 + dy, 168 + sgn * 74, 674 + dy * 2,
                 3.5, WHITE, 200)
    curve(bez((224, 792), (286, 786), (292, 724)), 20, (250, 170, 92))
    curve(bez((224, 792), (286, 786), (292, 724)), 20, (250, 170, 92))
    circle(292, 718, 13, CREAM)
    ellipse(128, 806, 26, 12, (250, 170, 92))
    ellipse(208, 806, 26, 12, (250, 170, 92))
    # flour paw prints wandering off
    for x, y in ((268, 838), (318, 866), (372, 844)):
        ellipse(x, y, 13, 10, WHITE, 170)
        for dx in (-12, 0, 12):
            circle(x + dx, y - 14, 5, WHITE, 170)


def props():
    # spilled flour sack, left of the robot
    poly([(268, 818), (292, 726), (356, 726), (378, 818)], (232, 205, 160))
    poly([(292, 726), (356, 726), (348, 756), (300, 756)], (205, 172, 122))
    ellipse(324, 730, 30, 12, WHITE)
    ellipse(404, 820, 62, 13, WHITE, 220)
    ellipse(360, 812, 34, 10, WHITE, 220)
    heart(324, 786, 17, CORAL)
    # rolling pin, right of the robot
    line(636, 842, 760, 812, 34, (232, 190, 138))
    line(612, 848, 640, 841, 16, WOOD_D)
    line(758, 813, 788, 806, 16, WOOD_D)
    # scattered flour puffs + wheat sprig
    for x, y, r in ((452, 848, 26), (600, 862, 20), (700, 886, 28),
                    (250, 896, 22), (842, 862, 18)):
        ellipse(x, y, r, r * 0.36, WHITE, 150)
    # a checkered tea towel hanging by the shelf
    rrect(872, 470, 68, 104, 8, WHITE)
    for i in range(3):
        rect(872, 486 + i * 32, 68, 13, CORAL, 170)
        rect(886 + i * 22, 470, 11, 104, CORAL, 120)


def loaf():
    # the hilariously lopsided sourdough: one heroic bulge, one shy side,
    # leaning like it is taking a bow
    cx, cy = 520, 240
    # soft shadow on the tray
    ellipse(cx + 6, cy + 118, 240, 30, (90, 50, 30), 70)
    # body: union of ellipses, fat left cheek, droopy right toe
    ellipse(cx - 60, cy, 215, 122, BREAD)
    ellipse(cx + 150, cy + 52, 128, 82, BREAD)
    ellipse(cx - 150, cy - 58, 122, 96, BREAD)
    ellipse(cx + 222, cy + 94, 60, 42, BREAD_D)
    # toasted shading along the bottom and the lean
    ellipse(cx - 40, cy + 74, 220, 62, BREAD_D, 120)
    ellipse(cx + 150, cy + 78, 120, 46, BREAD_D, 130)
    # golden highlight cap
    ellipse(cx - 86, cy - 66, 158, 66, BREAD_L, 200)
    ellipse(cx + 120, cy - 6, 84, 40, BREAD_L, 150)
    # flour dusting on top
    for x, y, rx in ((cx - 150, cy - 104, 48), (cx - 40, cy - 122, 58),
                     (cx + 74, cy - 66, 42), (cx + 168, cy - 22, 30)):
        ellipse(x, y, rx, rx * 0.34, WHITE, 62)
    for x, y in ((cx - 196, cy - 70), (cx - 96, cy - 128), (cx + 6, cy - 104),
                 (cx + 110, cy - 58), (cx - 150, cy - 20), (cx + 40, cy - 30)):
        circle(x, y, 6, WHITE, 150)
    # score slashes opening like a grin
    for x, y, w in ((cx - 168, cy - 58, 96), (cx - 52, cy - 84, 118),
                    (cx + 66, cy - 44, 92)):
        curve(bez((x - w / 2, y + 16), (x, y - 22), (x + w / 2, y + 10)),
              17, (255, 232, 190))
        curve(bez((x - w / 2, y + 16), (x, y - 22), (x + w / 2, y + 10)),
              7, (255, 248, 226))
    # a proud little face the loaf seems to be making
    circle(cx + 196, cy + 52, 9, INK)
    curve(bez((cx + 176, cy + 84), (cx + 198, cy + 98), (cx + 222, cy + 82)),
          7, INK)
    ellipse(cx + 158, cy + 82, 17, 11, PINK, 200)
    # steam hearts rising
    for x, y, s, a in ((cx - 286, cy - 96, 24, 220), (cx + 312, cy - 110, 22, 210),
                       (cx - 330, cy + 6, 17, 190), (cx + 338, cy - 6, 16, 190)):
        heart(x, y, s, CORAL, a)
    for x, y in ((cx - 262, cy - 150), (cx + 300, cy - 170)):
        star(x, y, 17, GOLD)


def robot():
    cx = 512
    ellipse(cx, 838, 190, 24, (90, 50, 30), 90)            # shadow
    # stubby legs + shoes
    rrect(cx - 92, 756, 52, 62, 20, TEAL_D)
    rrect(cx + 40, 756, 52, 62, 20, TEAL_D)
    ellipse(cx - 66, 826, 52, 20, CORAL_D)
    ellipse(cx + 66, 826, 52, 20, CORAL_D)
    ellipse(cx - 66, 818, 52, 14, CORAL)
    ellipse(cx + 66, 818, 52, 14, CORAL)
    # arms raised high, holding the tray (drawn before body at shoulders)
    curve(bez((cx - 118, 640), (cx - 238, 548), (cx - 252, 400)), 44, TEAL)
    curve(bez((cx + 118, 640), (cx + 238, 548), (cx + 252, 400)), 44, TEAL)
    # oven mitts
    for sgn in (-1, 1):
        circle(cx + sgn * 254, 386, 40, CORAL)
        circle(cx + sgn * 254 - sgn * 26, 410, 22, CORAL)
        for i in range(3):
            curve(bez((cx + sgn * 254 - 22 + i * 22, 364),
                      (cx + sgn * 254 - 22 + i * 22, 386),
                      (cx + sgn * 254 - 22 + i * 22, 406)), 5, CORAL_D, 160)
    # tray
    ellipse(cx, 374, 292, 34, (176, 188, 198))
    ellipse(cx, 366, 292, 34, (216, 226, 234))
    ellipse(cx, 364, 252, 26, (190, 202, 212))
    # round body
    ellipse(cx, 676, 152, 128, MINT)
    ellipse(cx - 52, 612, 84, 52, WHITE, 110)
    # apron: bib with straps, rounded skirt, heart and a spoon in the pocket
    line(cx - 78, 614, cx - 40, 566, 15, CORAL_D)
    line(cx + 78, 614, cx + 40, 566, 15, CORAL_D)
    rrect(cx - 92, 604, 184, 96, 26, CORAL)
    poly([(cx - 92, 660), (cx + 92, 660), (cx + 122, 776), (cx - 122, 776)],
         CORAL)
    ellipse(cx, 776, 122, 28, CORAL)
    rect(cx - 92, 604, 184, 18, CORAL_D)
    heart(cx, 664, 30, CREAM)
    line(cx + 34, 730, cx + 48, 700, 9, WOOD)              # spoon in pocket
    ellipse(cx + 51, 694, 12, 16, (216, 226, 234))
    rrect(cx - 54, 726, 108, 50, 12, CORAL_D)
    rrect(cx - 54, 726, 108, 15, 7, (232, 84, 76))
    # neck + head
    rect(cx - 34, 548, 68, 34, TEAL_D)
    rrect(cx - 168, 356, 336, 218, 92, (214, 240, 232))
    ellipse(cx - 84, 402, 96, 40, WHITE, 130)
    # ear caps
    circle(cx - 172, 468, 34, TEAL)
    circle(cx + 172, 468, 34, TEAL)
    circle(cx - 172, 468, 17, GOLD)
    circle(cx + 172, 468, 17, GOLD)
    # face screen
    rrect(cx - 132, 392, 264, 152, 66, (38, 52, 74))
    # eyes: huge, shining, looking up at the loaf
    for sgn in (-1, 1):
        ellipse(cx + sgn * 62, 452, 34, 44, WHITE)
        ellipse(cx + sgn * 62, 438, 21, 30, INK)
        circle(cx + sgn * 62 - 8, 424, 9, WHITE)
        circle(cx + sgn * 62 + 9, 450, 5, WHITE)
        # raised happy brows
        curve(bez((cx + sgn * 96, 398), (cx + sgn * 62, 380),
                  (cx + sgn * 30, 396)), 9, MINT)
    # open proud smile with a little tongue
    poly([(cx - 40, 502), (cx + 40, 502), (cx + 30, 540), (cx - 30, 540)], INK)
    ellipse(cx, 506, 40, 12, INK)
    ellipse(cx, 534, 24, 13, PINK)
    rect(cx - 40, 498, 80, 9, WHITE)
    # cheeks
    ellipse(cx - 104, 502, 24, 15, PINK, 220)
    ellipse(cx + 104, 502, 24, 15, PINK, 220)
    # flour dust: cheek, shoulder, apron, mitts (soft, not bubble-like)
    for x, y, rx, a in ((cx - 140, 520, 26, 130), (cx + 138, 428, 22, 120),
                        (cx - 96, 648, 30, 105), (cx + 88, 730, 26, 100),
                        (cx - 254, 370, 22, 160), (cx + 254, 370, 22, 160)):
        ellipse(x, y, rx, rx * 0.42, WHITE, a)
    for x, y in ((cx - 160, 470), (cx + 70, 640), (cx - 40, 770),
                 (cx + 150, 540), (cx - 120, 590)):
        circle(x, y, 7, WHITE, 200)


def sparkles():
    for x, y, r in ((120, 120, 16), (700, 150, 14), (958, 560, 15),
                    (66, 560, 13), (330, 96, 12)):
        star(x, y, r, GOLD, 230)
    for x, y in ((210, 96), (640, 84), (900, 150), (96, 700), (946, 700)):
        circle(x, y, 7, WHITE, 200)


def downscale_png():
    raw = bytearray()
    for y in range(N):
        raw.append(0)
        top, bot = rows[2 * y], rows[2 * y + 1]
        for x in range(N):
            i = x * 6
            raw.append((top[i] + top[i + 3] + bot[i] + bot[i + 3]) >> 2)
            raw.append((top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]) >> 2)
            raw.append((top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", N, N, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    background()
    oven_and_cat()
    props()
    robot()
    loaf()
    sparkles()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(downscale_png())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
