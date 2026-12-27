#!/usr/bin/env python3
"""One image: the cat who definitely didn't touch the sofa.

Stdlib-only PNG rasterizer (zlib + struct, no Pillow). Draws a big
orange tabby sitting primly beside a teal sofa whose cushion is
shredded open, stuffing spilling everywhere, while the cat wears a
halo and the widest, most innocent eyes it can manage. No text.
Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 960


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0)), min(self.w - 1, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h - 1, int(y1))
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx, y, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ring(self, cx, cy, rx, ry, thick, color):
        for y in range(int(cy - ry - thick), int(cy + ry + thick) + 1):
            for x in range(int(cx - rx - thick), int(cx + rx + thick) + 1):
                v = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if 0.72 < v < 1.28:
                    self.set(x, y, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], y, nodes[i + 1], y, color)

    def line(self, x1, y1, x2, y2, thick, color):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        r = thick / 2
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
        os.chmod(path, 0o644)
        return len(png)


# Palette
WALL = (246, 231, 205)
WALL_D = (238, 216, 182)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 66)
RUG = (196, 84, 76)
RUG_D = (168, 64, 58)
SOFA = (38, 128, 128)
SOFA_D = (26, 96, 100)
SOFA_L = (64, 158, 154)
CUSHION = (52, 146, 142)
STUFF = (255, 252, 240)
STUFF_D = (232, 222, 196)
CAT = (242, 150, 52)
CAT_D = (214, 112, 32)
CAT_L = (255, 196, 110)
CREAM = (255, 240, 214)
PINK = (244, 140, 150)
DARK = (42, 32, 28)
WHITE = (255, 255, 255)
GOLD = (250, 200, 60)


def stuffing_cloud(c, cx, cy, scale=1.0):
    """A puff of escaped sofa stuffing: overlapping pale blobs."""
    blobs = [(-46, 8, 34), (-18, -14, 40), (16, -18, 44), (48, 4, 36),
             (0, 14, 42), (-34, 22, 30), (36, 24, 30)]
    for dx, dy, r in blobs:
        c.circle(cx + dx * scale, cy + dy * scale, r * scale, STUFF_D)
    for dx, dy, r in blobs:
        c.circle(cx + dx * scale, cy + dy * scale - 6 * scale,
                 (r - 7) * scale, STUFF)


def claw_slashes(c, x, y, length=120, gap=26, angle=0.55):
    """Three parallel claw tears: dark slit, pale stuffing peeking out,
    and a curled fabric flap lifting off each cut."""
    for i in range(3):
        ox = i * gap
        x2 = x + ox + length * math.sin(angle)
        y2 = y + length * math.cos(angle)
        c.line(x + ox, y, x2, y2, 15, SOFA_D)
        c.line(x + ox, y, x2, y2, 8, STUFF)
        # torn flap: a pale-edged triangle peeling away from the slit
        mx, my = (x + ox + x2) / 2, (y + y2) / 2
        c.polygon([(mx, my), (mx + 30, my + 6), (mx + 8, my + 34)], SOFA_L)
        c.line(mx, my, mx + 30, my + 6, 4, STUFF_D)


def fur_tuft(c, cx, cy, scale=1.0):
    """A little fan of shed orange fur — evidence, everywhere."""
    for ang in (-1.1, -0.7, -0.35, 0.0, 0.35, 0.7, 1.1):
        c.line(cx, cy, cx + 34 * scale * math.sin(ang),
               cy - 20 * scale * math.cos(ang), 3.5 * scale, CAT_L)
    c.ellipse(cx, cy, 12 * scale, 6 * scale, CAT)


def loose_thread(c, x, y, length=70):
    """A dangling upholstery thread with a curl at the end."""
    pts = [(x + 7 * math.sin(i / 9), y + i) for i in range(0, length, 6)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        c.line(x1, y1, x2, y2, 4, STUFF_D)
    c.ring(pts[-1][0] + 8, pts[-1][1] + 8, 10, 10, 3, STUFF_D)


def draw_room(c):
    c.rect(0, 0, W, 660, WALL)
    for x in range(0, W, 160):  # faint wallpaper stripes
        c.rect(x, 0, x + 70, 660, WALL_D)
    c.rect(0, 650, W, 672, (210, 180, 140))          # skirting
    c.rect(0, 672, W, H, FLOOR)
    for y in range(700, H, 56):                       # floorboards
        c.rect(0, y, W, y + 5, FLOOR_D)
    c.ellipse(470, 858, 440, 86, RUG_D)               # rug
    c.ellipse(470, 850, 430, 80, RUG)
    c.ellipse(470, 850, 340, 58, (210, 110, 96))


def draw_sofa(c):
    # legs
    for x in (96, 600):
        c.rect(x, 742, x + 26, 792, (90, 58, 36))
    # backrest
    c.rrect(70, 300, 660, 580, 60, SOFA_D)
    c.rrect(88, 318, 642, 566, 50, SOFA)
    # back cushions: left intact, right mauled
    c.rrect(116, 344, 352, 548, 38, CUSHION)
    c.rrect(378, 344, 614, 548, 38, CUSHION)
    # the crime scene: right cushion torn open
    c.polygon([(430, 380), (560, 368), (596, 452), (548, 530),
               (448, 522), (412, 448)], SOFA_D)
    stuffing_cloud(c, 502, 448, 1.15)
    claw_slashes(c, 150, 386, 130, 30)
    claw_slashes(c, 404, 560, 84, 24)
    # seat cushions with a cat-shaped dent
    c.rrect(104, 540, 366, 660, 34, SOFA_L)
    c.rrect(380, 540, 626, 660, 34, SOFA_L)
    c.ellipse(500, 598, 104, 40, SOFA_D)              # dent
    c.ellipse(500, 590, 92, 34, CUSHION)
    # armrests
    c.rrect(52, 452, 168, 716, 48, SOFA_D)
    c.rrect(66, 466, 156, 700, 40, SOFA)
    c.rrect(576, 452, 692, 716, 48, SOFA_D)
    c.rrect(588, 466, 680, 700, 40, SOFA)
    claw_slashes(c, 596, 500, 96, 22)
    # base
    c.rrect(84, 644, 656, 756, 30, SOFA_D)
    c.rrect(100, 656, 640, 740, 24, SOFA)
    # stuffing spilling over the seat edge and onto the floor
    stuffing_cloud(c, 470, 668, 0.9)
    stuffing_cloud(c, 330, 792, 0.85)
    stuffing_cloud(c, 560, 812, 0.7)
    stuffing_cloud(c, 180, 828, 0.6)
    # toppled cushion on the floor, also shredded
    c.polygon([(120, 806), (300, 776), (348, 842), (176, 878)], CUSHION)
    c.polygon([(150, 812), (288, 788), (322, 836), (188, 862)], SOFA_L)
    claw_slashes(c, 196, 800, 56, 20)
    # shed fur on every surface the cat "never touched"
    for fx, fy, fs in ((238, 620, 1.0), (470, 420, 0.9), (618, 640, 0.8),
                       (140, 520, 0.8), (392, 846, 1.0), (660, 856, 0.9),
                       (258, 884, 0.8), (520, 700, 0.7)):
        fur_tuft(c, fx, fy, fs)
    # threads dangling from the wounds
    loose_thread(c, 452, 512, 76)
    loose_thread(c, 612, 596, 62)
    loose_thread(c, 196, 452, 58)


def draw_cat(c):
    cx = 798  # sitting primly to the right of the sofa
    # tail curled neatly around the front paws
    c.ellipse(cx + 6, 838, 128, 34, CAT_D)
    c.ellipse(cx + 6, 830, 122, 30, CAT)
    for i in range(4):
        c.line(cx - 92 + i * 52, 812, cx - 80 + i * 52, 848, 13, CAT_D)
    # haunches and body, upright and proper
    c.ellipse(cx - 84, 742, 62, 96, CAT)
    c.ellipse(cx + 84, 742, 62, 96, CAT)
    c.ellipse(cx, 688, 108, 168, CAT)
    c.ellipse(cx, 716, 66, 122, CREAM)               # chest bib
    # front legs straight down, paws together like a choirboy
    c.rrect(cx - 58, 664, cx - 8, 836, 24, CAT)
    c.rrect(cx + 8, 664, cx + 58, 836, 24, CAT)
    c.ellipse(cx - 33, 842, 36, 20, CAT_L)
    c.ellipse(cx + 33, 842, 36, 20, CAT_L)
    for dx in (-46, -33, -20, 20, 33, 46):            # toe beans lines
        c.line(cx + dx, 832, cx + dx, 850, 4, CAT_D)
    # tabby stripes on the body
    for i, y in enumerate((600, 640, 680)):
        c.line(cx - 100, y, cx - 62, y + 16, 12, CAT_D)
        c.line(cx + 100, y, cx + 62, y + 16, 12, CAT_D)
    # ears, alert and angelic
    c.polygon([(cx - 96, 452), (cx - 78, 336), (cx - 18, 414)], CAT)
    c.polygon([(cx + 96, 452), (cx + 78, 336), (cx + 18, 414)], CAT)
    c.polygon([(cx - 80, 432), (cx - 70, 368), (cx - 34, 414)], PINK)
    c.polygon([(cx + 80, 432), (cx + 70, 368), (cx + 34, 414)], PINK)
    # head
    c.ellipse(cx, 482, 118, 104, CAT)
    c.ellipse(cx, 530, 72, 52, CREAM)                # muzzle
    for dx in (-38, 0, 38):                          # forehead stripes
        c.line(cx + dx, 392, cx + dx, 428, 11, CAT_D)
    # enormous innocent eyes, gazing up and away from the sofa
    for dx in (-48, 48):
        c.ellipse(cx + dx, 478, 30, 38, WHITE)
        c.ellipse(cx + dx + 12, 460, 17, 23, DARK)   # pupils up-right
        c.circle(cx + dx + 18, 450, 7, WHITE)
        c.circle(cx + dx + 4, 472, 4, WHITE)
    # raised brows: who, me?
    c.line(cx - 76, 424, cx - 24, 410, 8, CAT_D)
    c.line(cx + 24, 410, cx + 76, 424, 8, CAT_D)
    # tiny nose and a small, blameless mouth
    c.polygon([(cx - 13, 518), (cx + 13, 518), (cx, 534)], PINK)
    c.line(cx, 534, cx, 544, 5, CAT_D)
    c.line(cx, 544, cx - 18, 554, 5, CAT_D)
    c.line(cx, 544, cx + 18, 554, 5, CAT_D)
    # whiskers
    for dy, tilt in ((-8, -14), (6, 0), (20, 14)):
        c.line(cx - 44, 524 + dy, cx - 132, 524 + dy + tilt, 4, (150, 120, 96))
        c.line(cx + 44, 524 + dy, cx + 132, 524 + dy + tilt, 4, (150, 120, 96))
    # damning traces the innocent face hopes nobody notices:
    # a wisp of stuffing on one ear and a puff stuck to the front paw
    stuffing_cloud(c, cx - 84, 356, 0.32)
    stuffing_cloud(c, cx + 44, 826, 0.36)
    loose_thread(c, cx + 58, 838, 34)
    # the halo, slightly crooked
    c.ring(cx + 10, 318, 74, 20, 10, GOLD)


def draw_details(c):
    """Everyday room detail that sells the story at thumbnail size."""
    # a picture frame knocked crooked on the wall (fish portrait inside)
    c.polygon([(150, 96), (356, 128), (336, 268), (132, 234)], (120, 80, 48))
    c.polygon([(168, 118), (336, 144), (320, 246), (154, 218)], (250, 244, 224))
    c.ellipse(244, 184, 52, 26, (110, 170, 200))       # fish body
    c.polygon([(292, 184), (322, 162), (322, 206)], (110, 170, 200))
    c.circle(218, 178, 6, DARK)
    # soft contact shadows so sofa and cat sit in the room
    c.ellipse(372, 800, 330, 34, (140, 96, 60))
    c.ellipse(798, 862, 140, 26, (150, 70, 62))
    # a toppled mug by the sofa leg, tea puddle spreading
    c.ellipse(716, 822, 58, 14, (196, 150, 96))
    c.rrect(688, 788, 742, 826, 10, (226, 96, 84))
    c.ring(748, 806, 16, 14, 7, (226, 96, 84))
    # yarn ball unravelled across the rug toward the cat's paw
    c.circle(596, 892, 34, (150, 96, 190))
    for dy in (-18, -6, 6, 18):
        c.line(566, 892 + dy, 626, 892 + dy - 8, 5, (122, 72, 164))
    pts = [(626 + i * 9, 884 + 12 * math.sin(i / 2.2)) for i in range(15)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        c.line(x1, y1, x2, y2, 5, (150, 96, 190))


def sparkle(c, cx, cy, r):
    c.polygon([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
               (cx + r // 4, cy + r // 4), (cx, cy + r),
               (cx - r // 4, cy + r // 4), (cx - r, cy),
               (cx - r // 4, cy - r // 4)], GOLD)


def main():
    c = Canvas(W, H, WALL)
    draw_room(c)
    draw_details(c)
    draw_sofa(c)
    draw_cat(c)
    # blush cheeks and halo sparkles: innocence, underlined
    c.ellipse(798 - 86, 522, 24, 14, (250, 170, 150))
    c.ellipse(798 + 86, 522, 24, 14, (250, 170, 150))
    for sx, sy, sr in ((700, 300, 20), (906, 282, 16), (884, 348, 12)):
        sparkle(c, sx, sy, sr)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    size = c.save_png(path)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
