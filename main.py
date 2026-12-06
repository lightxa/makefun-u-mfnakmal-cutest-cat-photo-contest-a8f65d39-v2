#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry, variant 2.

An original drawn illustration, not a photograph: a small cream-grey
kitten peeking out of a cardboard box on a wooden floor, paws draped
over the edge, wearing a tiny red knitted scarf, a snowy window behind
it and warm lamplight in front. Pure stdlib: the rasterizer and the
PNG encoder are written here by hand. Deterministic output.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            self.buf[o:o + 3] = bytes(rgb)

    def blend(self, x, y, rgb, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = self._off(x, y)
            b = self.buf
            b[o] = int(b[o] * (1 - a) + rgb[0] * a)
            b[o + 1] = int(b[o + 1] * (1 - a) + rgb[1] * a)
            b[o + 2] = int(b[o + 2] * (1 - a) + rgb[2] * a)

    def hline(self, x0, x1, y, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        o = self._off(x0, y)
        self.buf[o:o + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    def vline(self, x, y0, y1, rgb):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.set(x, y, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        for y in range(max(0, int(cy - ry)), min(self.h, int(cy + ry) + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.hline(int(cx - dx), int(cx + dx), y, rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def disc(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def polygon(self, pts, rgb):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                self.hline(int(xs[0]), int(xs[-1]), y, rgb)

    def thick_line(self, x0, y0, x1, y1, rgb, width):
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.disc(int(x), int(y), max(1, int(r)), rgb)

    def arc_points(self, cx, cy, rx, ry, a0, a1, n=48):
        pts = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        return pts

    def soft_disc(self, cx, cy, r, rgb, alpha):
        for y in range(max(0, int(cy - r)), min(self.h, int(cy + r) + 1)):
            dy = (y - cy) / r
            dx = r * math.sqrt(max(0.0, 1.0 - dy * dy))
            for x in range(max(0, int(cx - dx)), min(self.w, int(cx + dx) + 1)):
                d = math.hypot(x - cx, y - cy) / r
                a = alpha * max(0.0, 1.0 - d * d)
                if a > 0.01:
                    self.blend(x, y, rgb, a)


# ------------------------------------------------------------- PNG writer
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------- palette
WALL_TOP = (255, 244, 222)
WALL_BOT = (240, 216, 182)
SKY_TOP = (168, 200, 232)
SKY_BOT = (222, 236, 248)
SNOW = (255, 255, 255)
PINE = (88, 122, 96)
FRAME = (146, 96, 58)
FRAME_DARK = (116, 72, 40)
FLOOR = (188, 138, 84)
FLOOR_DARK = (158, 110, 62)
FLOOR_LIGHT = (210, 164, 108)
RUG = (216, 128, 96)
RUG_DARK = (186, 100, 74)
BOX = (198, 152, 96)
BOX_DARK = (168, 122, 70)
BOX_LIGHT = (222, 180, 126)
BOX_EDGE = (140, 98, 52)
FUR = (248, 238, 214)
FUR_GREY = (178, 178, 188)
FUR_GREY_DARK = (140, 140, 155)
FUR_SHADE = (228, 210, 178)
PINK = (244, 158, 148)
NOSE = (226, 110, 112)
EYE_GREEN = (96, 158, 96)
EYE_DARK = (40, 48, 36)
SCARF = (206, 64, 62)
SCARF_DARK = (168, 42, 44)
SCARF_LIGHT = (232, 110, 102)
MOUSE_GREY = (150, 150, 160)


def draw_room(cv, rng):
    # Warm cream wall, lighter at the top.
    for y in range(H):
        t = y / (H - 1)
        r = int(WALL_TOP[0] * (1 - t) + WALL_BOT[0] * t)
        g = int(WALL_TOP[1] * (1 - t) + WALL_BOT[1] * t)
        b = int(WALL_TOP[2] * (1 - t) + WALL_BOT[2] * t)
        cv.hline(0, W - 1, y, (r, g, b))
    # Warm lamplight glow from the upper left.
    cv.soft_disc(150, 130, 480, (255, 228, 175), 0.5)
    cv.soft_disc(880, 900, 380, (255, 220, 160), 0.22)

    # --- snowy window, upper right ---
    wx0, wy0, wx1, wy1 = 640, 80, 972, 560
    # sky inside the window
    for y in range(wy0, wy1):
        t = (y - wy0) / (wy1 - wy0)
        r = int(SKY_TOP[0] * (1 - t) + SKY_BOT[0] * t)
        g = int(SKY_TOP[1] * (1 - t) + SKY_BOT[1] * t)
        b = int(SKY_TOP[2] * (1 - t) + SKY_BOT[2] * t)
        cv.hline(wx0, wx1, y, (r, g, b))
    # snowy pine trees outside
    for tx, th in ((700, 260), (790, 330), (890, 240)):
        base = wy1
        for i in range(4):
            wdt = 110 - i * 22
            ytop = base - th + i * (th // 4)
            cv.polygon([(tx, ytop), (tx - wdt // 2, ytop + th // 3),
                        (tx + wdt // 2, ytop + th // 3)], PINE)
        cv.vline(tx, base - 40, base, (90, 70, 50))
    # snow drift along the window sill line
    for x in range(wx0, wx1 + 1):
        y = wy1 - 18 + int(7 * math.sin(x / 55.0))
        cv.vline(x, y, wy1, SNOW)
    # falling snowflakes inside the window
    for _ in range(46):
        x = rng.randint(wx0 + 12, wx1 - 12)
        y = rng.randint(wy0 + 12, wy1 - 40)
        r = rng.randint(2, 5)
        cv.disc(x, y, r, SNOW)
        cv.thick_line(x - r - 2, y, x + r + 2, y, SNOW, 1)
        cv.thick_line(x, y - r - 2, x, y + r + 2, SNOW, 1)
    # window frame: border bars only, so the sky, pines and snow
    # drawn above stay visible; plus cross bars and sill
    cv.polygon([(wx0 - 16, wy0 - 16), (wx1 + 16, wy0 - 16),
                (wx1 + 16, wy0), (wx0 - 16, wy0)], FRAME)
    cv.polygon([(wx0 - 16, wy1), (wx1 + 16, wy1),
                (wx1 + 16, wy1 + 16), (wx0 - 16, wy1 + 16)], FRAME)
    cv.polygon([(wx0 - 16, wy0), (wx0, wy0),
                (wx0, wy1), (wx0 - 16, wy1)], FRAME)
    cv.polygon([(wx1, wy0), (wx1 + 16, wy0),
                (wx1 + 16, wy1), (wx1, wy1)], FRAME)
    cv.hline(wx0, wx1, (wy0 + wy1) // 2 - 8, FRAME)
    cv.hline(wx0, wx1, (wy0 + wy1) // 2 + 8, FRAME)
    cv.vline((wx0 + wx1) // 2 - 8, wy0, wy1, FRAME)
    cv.vline((wx0 + wx1) // 2 + 8, wy0, wy1, FRAME)
    cv.polygon([(wx0 - 30, wy1 + 16), (wx1 + 30, wy1 + 16),
                (wx1 + 30, wy1 + 34), (wx0 - 30, wy1 + 34)], FRAME_DARK)
    # a few snowflakes resting on the sill
    for x in (700, 790, 900):
        cv.disc(x, wy1 + 22, 4, SNOW)

    # --- wooden floor ---
    for y in range(780, H):
        t = (y - 780) / (H - 780)
        r = int(FLOOR[0] * (1 - t) + FLOOR_DARK[0] * t)
        g = int(FLOOR[1] * (1 - t) + FLOOR_DARK[1] * t)
        b = int(FLOOR[2] * (1 - t) + FLOOR_DARK[2] * t)
        cv.hline(0, W - 1, y, (r, g, b))
    # plank seams and grain
    for py in range(800, H, 56):
        cv.hline(0, W - 1, py, FLOOR_DARK)
        cv.hline(0, W - 1, py + 1, FLOOR_LIGHT)
    for _ in range(70):
        gx = rng.randint(0, W - 1)
        gy = rng.randint(786, H - 4)
        ln = rng.randint(30, 130)
        cv.thick_line(gx, gy, gx + ln, gy + rng.randint(-2, 2),
                      FLOOR_DARK if rng.random() < 0.5 else FLOOR_LIGHT, 2)

    # --- round rug under the box ---
    cv.ellipse(512, 950, 360, 74, RUG)
    cv.ellipse(512, 950, 320, 58, RUG_DARK)
    cv.ellipse(512, 950, 290, 48, RUG)
    rng2 = random.Random(77)
    for a in range(0, 360, 6):
        rad = math.radians(a)
        x = 512 + int(340 * math.cos(rad))
        y = 950 + int(66 * math.sin(rad))
        cv.disc(x, y, 3, (244, 190, 160))


def draw_box(cv):
    # Open cardboard box, front face toward the viewer.
    # Left flap sticking out, right flap sticking out.
    cv.polygon([(150, 690), (252, 660), (252, 830), (150, 800)], BOX_LIGHT)
    cv.polygon([(874, 690), (772, 660), (772, 830), (874, 800)], BOX_LIGHT)
    cv.polygon([(150, 690), (252, 660), (252, 700), (150, 730)], BOX_DARK)
    cv.polygon([(874, 690), (772, 660), (772, 700), (874, 730)], BOX_DARK)
    # Front face with slightly wavy top edge (the kitten leans on it).
    top = []
    for x in range(252, 773, 8):
        top.append((x, 700 + int(6 * math.sin(x / 90.0))))
    poly = [(252, 1024)] + top + [(772, 1024)]
    cv.polygon(poly, BOX)
    # Corrugated texture: faint vertical lines on the lower face only,
    # skipping the tape strip in the middle.
    for x in range(270, 760, 26):
        if 490 <= x <= 545:
            continue
        cv.vline(x, 840, 1010, BOX_DARK)
        cv.vline(x + 4, 840, 1010, BOX_LIGHT)
    # Tape strip down the middle of the front face.
    cv.polygon([(500, 706), (536, 706), (536, 1024), (500, 1024)],
               (214, 176, 120))
    # A little red heart sticker on the box, left of centre.
    hx, hy = 330, 880
    cv.disc(hx - 14, hy - 6, 16, SCARF)
    cv.disc(hx + 14, hy - 6, 16, SCARF)
    cv.polygon([(hx - 28, hy - 2), (hx + 28, hy - 2), (hx, hy + 30)], SCARF)
    cv.disc(hx - 18, hy - 12, 5, SCARF_LIGHT)


def draw_tail(cv):
    # Fluffy grey tail curling up from behind the box on the left,
    # rising into the open wall space with its tip hooked over.
    # Drawn before the box so its base hides behind the cardboard.
    pts = []
    for i in range(25):
        t = i / 24
        x = 270 - 150 * math.sin(t * 1.5)
        if t > 0.75:
            x += 34 * (t - 0.75) / 0.25
        y = 760 - 205 * t
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                      int(pts[i + 1][0]), int(pts[i + 1][1]),
                      FUR_GREY, 42)
    for t in (0.35, 0.65):
        i = int(t * 24)
        cv.disc(int(pts[i][0]), int(pts[i][1]), 18, FUR_GREY_DARK)
        cv.disc(int(pts[i][0]), int(pts[i][1]), 12, FUR_GREY)
    cv.disc(int(pts[-1][0]), int(pts[-1][1]), 21, FUR)
    cv.disc(int(pts[-1][0]) - 5, int(pts[-1][1]) - 5, 12, FUR_GREY)


def fur_strokes(cv, cx, cy, rx, ry, rng, n):
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x = cx + rx * rr * math.cos(a)
        y = cy + ry * rr * math.sin(a)
        ang = a + math.pi / 2 + rng.uniform(-0.4, 0.4)
        ln = rng.uniform(5, 10)
        col = FUR_SHADE if rng.random() < 0.8 else FUR_GREY
        cv.thick_line(int(x), int(y),
                      int(x + ln * math.cos(ang)), int(y + ln * math.sin(ang)),
                      col, 2)


def draw_kitten(cv, rng):
    hx, hy = 512, 560
    # Soft shadow of the kitten on the box front.
    cv.soft_disc(512, 760, 210, (120, 80, 40), 0.30)

    # Ears: tall triangles, left ear grey, right ear cream, pink inside.
    cv.polygon([(380, 470), (408, 340), (486, 440)], FUR_GREY)
    cv.polygon([(644, 470), (616, 340), (538, 440)], FUR)
    cv.polygon([(398, 452), (416, 368), (466, 432)], PINK)
    cv.polygon([(626, 452), (608, 368), (558, 432)], PINK)
    # Grey patch over the left ear and eye.
    cv.polygon([(380, 470), (408, 340), (486, 440)], FUR_GREY)
    cv.ellipse(430, 470, 62, 78, FUR_GREY)

    # Big round head, cream with a grey patch on the left side.
    cv.ellipse(hx, hy, 185, 168, FUR)
    cv.ellipse(hx, hy + 58, 112, 86, (252, 246, 228))
    cv.ellipse(430, 470, 62, 78, FUR_GREY)
    # Grey patch on the right cheek too, smaller.
    cv.ellipse(622, 640, 44, 52, FUR_GREY)
    fur_strokes(cv, hx, hy, 178, 160, rng, 170)

    # Huge green eyes, the heart of the picture, looking up at the viewer.
    for ex in (442, 582):
        cv.disc(ex, hy - 6, 44, (255, 252, 240))
        cv.disc(ex, hy - 6, 38, EYE_GREEN)
        cv.ellipse(ex, hy - 6, 12, 28, EYE_DARK)
        cv.disc(ex - 12, hy - 22, 10, (255, 255, 255))
        cv.disc(ex + 12, hy + 8, 5, (255, 255, 255))
        pts = cv.arc_points(ex, hy - 6, 42, 42, math.pi * 1.08,
                            math.pi * 1.92, 20)
        for i in range(len(pts) - 1):
            cv.thick_line(int(pts[i][0]), int(pts[i][1]),
                          int(pts[i + 1][0]), int(pts[i + 1][1]),
                          FUR_GREY_DARK, 4)
    # Tiny pink nose and a little open mouth, mid-mew.
    cv.polygon([(hx - 18, hy + 66), (hx + 18, hy + 66), (hx, hy + 88)], NOSE)
    cv.disc(hx, hy + 100, 8, (150, 70, 70))
    cv.thick_line(hx, hy + 88, hx, hy + 96, FUR_GREY_DARK, 3)
    cv.thick_line(hx, hy + 96, hx - 20, hy + 106, FUR_GREY_DARK, 3)
    cv.thick_line(hx, hy + 96, hx + 20, hy + 106, FUR_GREY_DARK, 3)
    # Blush spots.
    cv.soft_disc(hx - 100, hy + 66, 26, (244, 150, 130), 0.45)
    cv.soft_disc(hx + 100, hy + 66, 26, (244, 150, 130), 0.45)
    # Whiskers, long and fine, three a side.
    for wy, spread in ((hy + 58, 1.0), (hy + 74, 1.15), (hy + 90, 1.3)):
        cv.thick_line(hx - 96, wy, hx - 215, wy - int(24 * spread),
                      (252, 246, 232), 3)
        cv.thick_line(hx + 96, wy, hx + 215, wy - int(24 * spread),
                      (252, 246, 232), 3)

    # Tiny red knitted scarf around the neck, knot and tail over the box.
    for sx in range(392, 633, 10):
        y = 716 + int(5 * math.sin(sx / 40.0))
        cv.thick_line(sx, y, sx + 10, y, SCARF, 26)
    for sx in range(392, 633, 20):
        y = 716 + int(5 * math.sin(sx / 40.0))
        cv.thick_line(sx, y - 12, sx, y + 12, SCARF_DARK, 3)
    # Knot at the front, slightly left of centre.
    cv.disc(470, 742, 26, SCARF)
    cv.disc(470, 742, 18, SCARF_LIGHT)
    cv.thick_line(470, 742, 462, 742, SCARF_DARK, 3)
    # Scarf tail hanging down the box front.
    cv.polygon([(452, 760), (488, 760), (496, 880), (444, 880)], SCARF)
    cv.polygon([(452, 760), (488, 760), (488, 800), (452, 800)], SCARF_DARK)
    for sy in range(790, 880, 18):
        cv.thick_line(452, sy, 488, sy, SCARF_DARK, 3)
    cv.polygon([(444, 880), (496, 880), (470, 908)], SCARF)
    # Fringe on the scarf tail.
    for fx in range(448, 494, 9):
        cv.thick_line(fx, 900, fx, 918, SCARF_DARK, 3)

    # Paws draped over the front edge of the box.
    for px in (372, 652):
        cv.ellipse(px, 742, 58, 44, FUR)
        cv.ellipse(px, 752, 44, 32, (252, 246, 228))
        for dx in (-20, 0, 20):
            cv.thick_line(px + dx, 768, px + dx, 786, FUR_GREY_DARK, 3)
        # Little grey toe tips.
        for dx in (-20, 0, 20):
            cv.disc(px + dx, 788, 5, FUR_GREY)


def draw_toy_mouse(cv):
    # A small grey toy mouse on the floor, right of the box.
    mx, my = 872, 940
    cv.soft_disc(mx, my + 14, 60, (120, 80, 40), 0.30)
    cv.ellipse(mx, my, 52, 34, MOUSE_GREY)
    cv.ellipse(mx + 42, my - 12, 26, 22, MOUSE_GREY)
    cv.disc(mx + 34, my - 30, 14, MOUSE_GREY)
    cv.disc(mx + 34, my - 30, 8, PINK)
    cv.disc(mx + 58, my - 26, 12, MOUSE_GREY)
    cv.disc(mx + 58, my - 26, 7, PINK)
    cv.disc(mx + 62, my - 16, 4, EYE_DARK)
    cv.disc(mx + 66, my - 6, 4, NOSE)
    # String tail curling away.
    cv.thick_line(mx - 50, my + 6, 800, my + 22, SCARF_DARK, 3)
    cv.thick_line(800, my + 22, 782, my + 8, SCARF_DARK, 3)


def add_grain(cv, rng):
    for _ in range(42000):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        d = rng.randint(-8, 8)
        o = (y * W + x) * 3
        b = cv.buf
        b[o] = max(0, min(255, b[o] + d))
        b[o + 1] = max(0, min(255, b[o + 1] + d))
        b[o + 2] = max(0, min(255, b[o + 2] + d))


def main():
    rng = random.Random(20261206)
    cv = Canvas(W, H)
    draw_room(cv, rng)
    draw_tail(cv)
    draw_box(cv)
    draw_kitten(cv, rng)
    draw_toy_mouse(cv)
    add_grain(cv, rng)
    size = write_png(cv, OUT)
    print(f"wrote {OUT}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
