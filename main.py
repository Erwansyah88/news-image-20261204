"""news-image-20261204 — Sum up 4 December 2026 in one image.

Draws, with the Python standard library only, a single editorial
illustration of the day's biggest stories (verified 4 Dec 2026):
  * Kyiv — Russian strikes hit a shopping centre in Obolon for the
    third straight day of daytime attacks; the city mourns.
  * Caracas — Edmundo Gonzalez returns from two years of exile in
    Spain, welcomed by Maria Corina Machado, after Maduro's fall.
  * Gaza — floods swamp 20,000 tents; a 500-strong international
    stabilisation force is planned within 60 days.
  * Markets — Bitcoin plunges about 8% toward $50,000, a two-year low.
  * Washington — Nvidia chief Jensen Huang tells the Senate he believes
    Nvidia chips have been smuggled into China.
  * The sky — Europe's Gaia telescope releases a map of two billion
    stars.

The picture is one scene: a dawn sky full of Gaia stars over a city
burning on the left and a crowd welcoming a returning plane on the
right, with the day's market crash drawn as a glowing red fissure
across the foreground. No network, no third-party packages, fully
deterministic: two runs write identical bytes.
"""

import math
import os
import random
import struct
import tempfile
import zlib

W = 1024
H = 1024

RNG = random.Random(20261204)


# ---------------------------------------------------------------- canvas

class Canvas:
    """A plain RGB canvas backed by a bytearray."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = rgb[0]
            self.px[i + 1] = rgb[1]
            self.px[i + 2] = rgb[2]

    def blend(self, x, y, rgb, alpha):
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            if alpha >= 1:
                self.set(x, y, rgb)
                return
            i = (y * self.w + x) * 3
            for c in range(3):
                self.px[i + c] = int(self.px[i + c] * (1.0 - alpha)
                                     + rgb[c] * alpha)

    def fill_rect(self, x0, y0, x1, y1, rgb):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(x1))
        y1 = min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def fill_circle(self, cx, cy, r, rgb, alpha=1.0):
        for y in range(int(cy - r), int(cy + r) + 1):
            dy = y - cy
            rest = r * r - dy * dy
            if rest < 0:
                continue
            dx = int(math.sqrt(rest))
            for x in range(int(cx - dx), int(cx + dx) + 1):
                self.blend(x, y, rgb, alpha)

    def glow(self, cx, cy, r, rgb, peak=0.85):
        """Soft radial glow, strongest at the centre, fading out."""
        x0 = int(max(0, cx - r))
        x1 = int(min(self.w, cx + r))
        y0 = int(max(0, cy - r))
        y1 = int(min(self.h, cy + r))
        for y in range(y0, y1):
            dy = (y - cy) / r
            for x in range(x0, x1):
                dx = (x - cx) / r
                d = dx * dx + dy * dy
                if d < 1:
                    a = peak * (1 - d) * (1 - d)
                    self.blend(x, y, rgb, a)

    def line(self, x0, y0, x1, y1, rgb, width=1, alpha=1.0):
        """Bresenham line with a square brush."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        r = width // 2
        while True:
            for oy in range(-r, r + 1):
                for ox in range(-r, r + 1):
                    self.blend(x + ox, y + oy, rgb, alpha)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def polygon(self, points, rgb, alpha=1.0):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in points]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.blend(x, y, rgb, alpha)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- png

def write_png(path, width, height, px):
    raw = b"".join(
        b"\x00" + bytes(px[y * width * 3:(y + 1) * width * 3])
        for y in range(height)
    )

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- font (5x7)

FONT = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(cv, x, y, text, scale, rgb):
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    cv.fill_rect(x + col_i * scale, y + row_i * scale,
                                 x + (col_i + 1) * scale,
                                 y + (row_i + 1) * scale, rgb)
        x += 6 * scale


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- scene

SKY_STOPS = [
    (0, (7, 9, 34)),
    (300, (20, 16, 58)),
    (520, (52, 26, 66)),
    (680, (110, 44, 58)),
    (800, (196, 96, 44)),
    (880, (232, 138, 54)),
    (1024, (16, 10, 16)),
]


def paint_sky(cv):
    for y in range(H):
        for (y0, c0), (y1, c1) in zip(SKY_STOPS, SKY_STOPS[1:]):
            if y0 <= y <= y1:
                t = (y - y0) / max(1, y1 - y0)
                cv.fill_rect(0, y, W, y + 1, lerp(c0, c1, t))
                break


def paint_stars(cv):
    # Gaia's two-billion-star map: a dense diagonal Milky Way band
    # over a field of scattered stars.
    for _ in range(240):
        t = RNG.random()
        x = int(t * W)
        y = int(30 + t * 430 + RNG.gauss(0, 55))
        if 0 <= y < 700:
            bright = RNG.random()
            col = (235, 238, 255) if bright > 0.85 else (200, 205, 240)
            cv.set(x, y, col)
            if bright > 0.97:
                cv.set(x + 1, y, col)
                cv.set(x, y + 1, col)
    for _ in range(700):
        x = RNG.randrange(0, W)
        y = RNG.randrange(0, 700)
        b = RNG.random()
        if b > 0.6:
            col = (220, 224, 250)
            cv.set(x, y, col)
            if b > 0.93:
                cv.set(x + 1, y, col)


def paint_sun(cv):
    cv.glow(700, 745, 330, (255, 170, 70), 0.55)
    cv.glow(700, 745, 190, (255, 205, 110), 0.80)
    cv.fill_circle(700, 745, 148, (255, 203, 100))
    cv.fill_circle(700, 730, 108, (255, 228, 158))
    cv.fill_circle(700, 718, 62, (255, 242, 200))


def paint_plane(cv):
    # A returning airliner crossing the dawn sun (Gonzalez flies home),
    # placed on the sun's clear right side so no tower hides it.
    dark = (16, 12, 22)
    cv.line(716, 668, 848, 660, dark, width=4)
    cv.line(776, 664, 748, 690, dark, width=4)
    cv.line(810, 662, 836, 684, dark, width=4)
    cv.polygon([(716, 668), (732, 652), (742, 664)], dark)
    cv.polygon([(848, 660), (832, 650), (826, 660)], dark)


def paint_kyiv(cv):
    # Kyiv skyline at night: dark towers, warm windows, a shopping
    # centre burning, smoke rising, searchlights sweeping the sky.
    base = 872
    dark = (10, 10, 24)
    heights = [300, 210, 340, 180, 260, 150, 300, 230, 190, 320, 170]
    widths = [64, 48, 72, 56, 60, 44, 68, 52, 58, 66, 46]
    x = 36
    for hgt, wdt in zip(heights, widths):
        cv.fill_rect(x, base - hgt, x + wdt, base, dark)
        if hgt >= 300:
            cv.line(x + wdt // 2, base - hgt, x + wdt // 2,
                    base - hgt - 34, dark, width=3)
        for wy in range(base - hgt + 16, base - 12, 22):
            for wx in range(x + 9, x + wdt - 9, 16):
                if RNG.random() < 0.45:
                    cv.fill_rect(wx, wy, wx + 5, wy + 7, (255, 196, 90))
        x += wdt + 6
    # Searchlight beams from the tallest tower, kept faint and narrow.
    cv.polygon([(128, 572), (146, 572), (268, 120), (232, 120)],
               (220, 225, 255), 0.05)
    cv.polygon([(334, 532), (350, 532), (480, 180), (446, 180)],
               (220, 225, 255), 0.04)
    # Ukrainian flag on the tallest tower, on a pole from its roof.
    cv.line(300, 532, 300, 494, (30, 30, 40), width=3)
    cv.fill_rect(300, 494, 336, 506, (0, 91, 187))
    cv.fill_rect(300, 506, 336, 518, (255, 213, 0))
    # Fire at the shopping centre.
    cv.glow(268, 806, 150, (255, 120, 30), 0.70)
    cv.glow(268, 836, 92, (255, 190, 60), 0.85)
    cv.polygon([(232, 872), (268, 762), (304, 872)], (255, 122, 26))
    cv.polygon([(248, 872), (268, 800), (288, 872)], (255, 190, 60))
    cv.polygon([(258, 872), (268, 826), (278, 872)], (255, 232, 140))
    # Smoke rising almost straight up, soft and faint.
    for i in range(12):
        sx = 268 - i * 6 + RNG.randint(-10, 10)
        sy = 800 - i * 26
        r = 30 + i * 6
        cv.fill_circle(sx, sy, r, (122, 118, 130), 0.06 + 0.01 * (i % 3))


def paint_crowd(cv):
    # A hill on the right crowded with people welcoming the return,
    # waving the Venezuelan tricolour against the dawn.
    pts = []
    for a in range(0, 181, 6):
        rad = math.radians(a)
        pts.append((800 + 270 * math.cos(rad), 960 - 130 * math.sin(rad)))
    pts += [(1070, 1024), (530, 1024)]
    cv.polygon(pts, (14, 10, 18))
    # Crowd silhouettes along the hilltop.
    for x in range(575, 985, 15):
        y = int(882 - 52 * math.sin(math.pi * (x - 560) / 430)
                + RNG.randint(-4, 4))
        cv.fill_circle(x, y - 8, 6, (8, 8, 14))
        cv.polygon([(x - 9, y + 16), (x - 7, y - 2),
                    (x + 7, y - 2), (x + 9, y + 16)], (8, 8, 14))
        if RNG.random() < 0.35:
            cv.line(x + 4, y - 2, x + 14, y - 22, (8, 8, 14), width=3)
    # Flag pole and the waving tricolour.
    cv.line(830, 700, 830, 892, (42, 42, 52), width=4)
    bands = [(252, 210, 0), (0, 56, 147), (207, 20, 43)]
    for band_i, col in enumerate(bands):
        for dx in range(170):
            off = int(6 * math.sin((dx / 170.0) * math.pi * 1.5 + 0.6))
            cv.fill_rect(830 + dx, 700 + band_i * 32 + off,
                         831 + dx, 700 + (band_i + 1) * 32 + off, col)
    # Eight stars in an arc on the blue band.
    for k in range(8):
        ang = math.pi * (0.15 + 0.7 * k / 7.0)
        sx = 830 + 85 + int(52 * math.cos(ang))
        sy = 700 + 48 + int(14 * math.sin(ang))
        cv.fill_circle(sx, sy, 2, (255, 255, 255))


def paint_chart(cv):
    # The day's market crash: Bitcoin's red plunge drawn as a glowing
    # fissure across the foreground.
    pts = [(40, 936), (140, 928), (220, 950), (330, 942), (430, 968),
           (540, 958), (640, 986), (760, 978), (870, 1004), (990, 996)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.line(x0, y0, x1, y1, (255, 90, 40), width=11, alpha=0.25)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.line(x0, y0, x1, y1, (255, 64, 48), width=5)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.line(x0, y0, x1, y1, (255, 150, 120), width=2)
    cv.polygon([(978, 984), (1002, 1000), (976, 1010)], (255, 64, 48))


def paint_frame_and_caption(cv):
    gold = (198, 158, 74)
    cv.fill_rect(0, 0, W, 8, gold)
    cv.fill_rect(0, H - 8, W, H, gold)
    cv.fill_rect(0, 0, 8, H, gold)
    cv.fill_rect(W - 8, 0, W, H, gold)
    cv.fill_rect(12, 12, W - 12, 14, (120, 90, 40))
    cv.fill_rect(12, H - 14, W - 12, H - 12, (120, 90, 40))
    date = "4 DECEMBER 2026"
    dx = (W - text_width(date, 3)) // 2
    draw_text(cv, dx, 30, date, 3, (255, 214, 130))
    draw_text(cv, 60, 902, "BTC -8%", 2, (255, 110, 90))


# ---------------------------------------------------------------- output

def resolve_output_dir():
    candidates = [
        os.environ.get("MAKEFUN_OUTPUT_DIR"),
        "/output",
        os.path.dirname(os.path.abspath(__file__)),
        os.getcwd(),
        tempfile.gettempdir(),
    ]
    for cand in candidates:
        if cand and os.path.isdir(cand) and os.access(cand, os.W_OK):
            return cand
    return tempfile.gettempdir()


def main():
    cv = Canvas(W, H)
    paint_sky(cv)
    paint_stars(cv)
    paint_sun(cv)
    paint_plane(cv)
    paint_kyiv(cv)
    paint_crowd(cv)
    paint_chart(cv)
    paint_frame_and_caption(cv)
    out_dir = resolve_output_dir()
    out_path = os.path.join(out_dir, "entry.png")
    write_png(out_path, W, H, cv.px)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
