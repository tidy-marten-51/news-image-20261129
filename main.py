#!/usr/bin/env python3
"""The World Today -- front page for Sunday 29 November 2026.

Draws a 1000x1000 newspaper front page summing up the day's world news
and writes it as a PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).

Python 3.13, standard library only. No network, no clock, no randomness:
two runs write byte-identical files. All text is drawn with a small bitmap
font defined in this file; every picture is flat shapes drawn by hand.

Stories (all happened or first reported on Sunday 29 November 2026):
  lead   Spain votes in a snap general election; the far right may enter
         national government for the first time since Franco.
  left   Pakistan sends troops to Saudi Arabia as Houthi attacks step up.
  right  Iran and the US trade messages; Iran says it downed a drone
         over the Strait of Hormuz.
  col 1  Netanyahu meets rival Eisenkot over a unity government.
  col 2  Britain's benefits system still offline after a cyberattack.
  col 3  Myanmar airstrike toll put at 70-plus in reports on Sunday.
"""

import os
import struct
import zlib
from pathlib import Path

W, H = 1000, 1000

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)   # newsprint cream
INK = (18, 18, 18)        # near-black ink
GREY = (110, 108, 100)
RED = (176, 32, 32)       # kicker red
BLUE = (28, 58, 110)      # deep blue
SKY = (176, 205, 228)
SEA = (44, 96, 140)
SAND = (226, 205, 160)
GREEN = (46, 110, 62)
ORANGE = (224, 122, 26)
YELLOW = (240, 196, 64)
WHITE = (255, 255, 255)
DARK = (40, 40, 44)
GOLD = (184, 138, 30)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 bits, top row first. Only capitals, digits and
# common punctuation are needed: all text is upper-cased before drawing.
FONT = {
    'A': (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'B': (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    'C': (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    'D': (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    'E': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    'F': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    'G': (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    'H': (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'I': (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    'J': (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    'K': (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    'L': (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    'M': (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    'N': (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    'O': (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'P': (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    'Q': (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    'R': (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    'S': (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    'T': (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    'U': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'V': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    'W': (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    'X': (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    'Y': (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    'Z': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    '0': (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    '1': (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    '2': (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    '3': (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    '4': (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    '5': (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    '6': (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    '7': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    '8': (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    '9': (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0b01100, 0b01100),
    ',': (0, 0, 0, 0, 0b01100, 0b00100, 0b01000),
    "'": (0b00100, 0b00100, 0b01000, 0, 0, 0, 0),
    '!': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100),
    '?': (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100),
    '-': (0, 0, 0, 0b01110, 0, 0, 0),
    ':': (0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0),
    ';': (0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000),
    '/': (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    '(': (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ')': (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    '%': (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    '&': (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    '+': (0, 0b00100, 0b00100, 0b01110, 0b00100, 0b00100, 0),
    '=': (0, 0, 0b11111, 0, 0b11111, 0, 0),
    '$': (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    '"': (0b01010, 0b01010, 0b01010, 0, 0, 0, 0),
    '*': (0, 0b10101, 0b01110, 0b10101, 0, 0, 0),
    '#': (0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010),
    '<': (0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
    '>': (0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    '_': (0, 0, 0, 0, 0, 0, 0b11111),
    '|': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
}


def glyph(ch):
    """Bitmap rows for a character; unknown characters draw as a space."""
    return FONT.get(ch.upper(), FONT[' '])


def text_width(text, scale):
    """Pixel width of text drawn at this scale (5px glyph + 1px gap)."""
    return len(text) * 6 * scale - scale


def wrap(text, max_width, scale):
    """Word-wrap upper-cased text into lines no wider than max_width."""
    words = text.upper().split(' ')
    lines, cur = [], ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill(self, x, y, w, h, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[base:base + (x1 - x0) * 3] = row

    def rect(self, x, y, w, h, color, thick=1):
        self.fill(x, y, w, thick, color)
        self.fill(x, y + h - thick, w, thick, color)
        self.fill(x, y, thick, h, color)
        self.fill(x + w - thick, y, thick, h, color)

    def hline(self, x, y, w, color, thick=1):
        self.fill(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill(x, y, thick, h, color)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill(cx - dx, yy, 2 * dx + 1, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Fill by scanlines: sort vertices by y, walk the two edges.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            t1 = (y - ay) / (cy - ay) if cy != ay else 0.0
            xa = ax + (cx - ax) * t1
            if y < by:
                t2 = (y - ay) / (by - ay) if by != ay else 0.0
                xb = ax + (bx - ax) * t2
            else:
                t2 = (y - by) / (cy - by) if cy != by else 0.0
                xb = bx + (cx - bx) * t2
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            self.fill(lo, y, hi - lo + 1, 1, color)

    # ------------------------------------------------------------ text
    def text(self, x, y, s, scale, color, bold=False):
        """Draw text at (x, y); returns the x just past the last glyph.
        bold draws each glyph twice, 1px apart, for a heavier headline."""
        cx = x
        for ch in s.upper():
            rows = glyph(ch)
            for ry in range(7):
                bits = rows[ry]
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        self.fill(cx + rx * scale, y + ry * scale,
                                  scale, scale, color)
                        if bold:
                            self.fill(cx + rx * scale + 1, y + ry * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx - scale

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def block(self, x, y, s, scale, color, max_width, leading=None):
        """Wrapped paragraph; returns the y just below the last line."""
        lh = leading if leading is not None else 10 * scale
        for line in wrap(s, max_width, scale):
            self.text(x, y, line, scale, color)
            y += lh
        return y


# ------------------------------------------------------------------ png
def png_bytes(canvas):
    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        return out + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        start = y * canvas.w * 3
        raw += canvas.px[start:start + canvas.w * 3]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


# ------------------------------------------------------------- pictures
# Every picture is drawn from its (x, y, w, h) box with relative
# coordinates, so the same scene works at any panel size.
def draw_ballot(c, x, y, w, h):
    """Lead picture: a polling station with a Spanish flag and a ballot box."""
    c.fill(x, y, w, h, SKY)
    c.fill(x, y + h - 26, w, 26, SAND)                       # ground
    # Polling station building, Spanish flag colours on its front.
    c.fill(x + 40, y + 60, w - 80, h - 86, WHITE)
    c.fill(x + 40, y + 60, w - 80, 16, RED)
    c.fill(x + 40, y + 76, w - 80, 16, YELLOW)
    c.fill(x + 40, y + 92, w - 80, 16, RED)
    c.fill(x + 58, y + 128, 30, 26, BLUE)                    # window
    c.fill(x + w - 88, y + 128, 30, 26, BLUE)                # window
    c.fill(x + w // 2 - 14, y + h - 66, 28, 40, DARK)        # door
    # Ballot box in front, with a slip going in.
    c.fill(x + w // 2 - 52, y + h - 108, 104, 52, BLUE)
    c.fill(x + w // 2 - 58, y + h - 118, 116, 10, BLUE)
    c.fill(x + w // 2 - 8, y + h - 142, 16, 24, WHITE)
    c.fill(x + w // 2 - 8, y + h - 142, 16, 4, RED)
    # A short queue of voters waiting outside.
    for i, dx in enumerate((30, 66, 102)):
        c.disc(x + dx, y + h - 58, 7, DARK)
        c.fill(x + dx - 6, y + h - 50, 12, 26, (90 + i * 30, 60, 60))
    c.disc(x + w - 40, y + 34, 16, YELLOW)                   # sun


def draw_convoy(c, x, y, w, h):
    """Pakistan picture: desert road, a small troop convoy, low sun."""
    c.fill(x, y, w, h, SKY)
    c.fill(x, y + h - 46, w, 46, SAND)                       # desert
    c.fill(x, y + h - 46, w, 4, (200, 170, 120))             # horizon
    for dx in range(0, w, 34):                               # dunes
        c.fill(x + dx, y + h - 30, 20, 4, (210, 180, 130))
    for i, bx in enumerate((16, 62, 108)):                   # trucks
        c.fill(x + bx, y + h - 78, 38, 26, GREEN if i % 2 == 0 else DARK)
        c.fill(x + bx + 38, y + h - 70, 14, 18, DARK)        # cab
        c.disc(x + bx + 10, y + h - 50, 5, INK)              # wheels
        c.disc(x + bx + 30, y + h - 50, 5, INK)
        c.disc(x + bx + 48, y + h - 50, 5, INK)
    c.disc(x + w - 26, y + 26, 15, YELLOW)                   # low sun
    c.fill(x + 8, y + 12, 6, 34, DARK)                       # signpost
    c.fill(x + 8, y + 12, 34, 10, RED)


def draw_strait(c, x, y, w, h):
    """Iran picture: the Strait at dusk, a drone and a radar sweep."""
    c.fill(x, y, w, h, (24, 40, 74))
    c.fill(x, y + h - 34, w, 34, SEA)                        # strait
    for dx in range(0, w, 26):                               # waves
        c.fill(x + dx, y + h - 28, 16, 3, (120, 180, 210))
    for fx, fy in ((0.15, 0.18), (0.55, 0.1), (0.85, 0.28)):  # stars
        c.disc(x + int(w * fx), y + int(h * fy), 2, WHITE)
    dx, dy = x + int(w * 0.55), y + int(h * 0.42)            # drone
    c.fill(dx - 14, dy, 28, 3, WHITE)
    c.fill(dx, dy - 9, 3, 20, WHITE)
    c.disc(dx, dy, 3, WHITE)
    # Radar mast on the shore, sweeping arc.
    c.fill(x + 18, y + h - 78, 4, 44, WHITE)
    c.disc(x + 20, y + h - 80, 7, YELLOW)
    for k in range(4):
        c.disc(x + 34 + k * 9, y + h - 92 - k * 6, 2, YELLOW)
    c.disc(x + w - 24, y + 24, 13, ORANGE)                   # low sun


def draw_knesset_mini(c, x, y, w, h):
    """Israel picture: a small parliament front with a dome."""
    c.fill(x, y, w, h, (214, 226, 238))
    c.fill(x + 14, y + 18, w - 28, h - 18, WHITE)            # block
    c.disc(x + w // 2, y + 18, 22, BLUE)                     # dome
    c.fill(x + w // 2 - 22, y + 18, 44, 4, BLUE)
    for i in range(5):                                       # columns
        c.fill(x + 22 + i * 52, y + 24, 16, h - 32, (180, 190, 205))
    c.fill(x + 8, y + h - 8, w - 16, 8, DARK)                # steps


def draw_computer_mini(c, x, y, w, h):
    """Britain picture: a desktop screen showing a warning sign."""
    c.fill(x, y, w, h, (222, 226, 232))
    c.fill(x + 46, y + 6, w - 92, h - 22, DARK)              # screen
    c.fill(x + 52, y + 12, w - 104, h - 34, (30, 60, 110))   # display
    c.triangle(x + w // 2, y + 14, x + w // 2 - 16, y + h - 30,
               x + w // 2 + 16, y + h - 30, YELLOW)          # warning
    c.fill(x + w // 2 - 2, y + 20, 4, 12, INK)
    c.disc(x + w // 2, y + h - 36, 2, INK)
    c.fill(x + w // 2 - 30, y + h - 16, 60, 4, DARK)         # stand
    c.fill(x + 30, y + h - 8, w - 60, 6, GREY)               # keyboard


def draw_village_mini(c, x, y, w, h):
    """Myanmar picture: village houses with a smoke plume rising."""
    c.fill(x, y, w, h, SKY)
    c.fill(x, y + h - 14, w, 14, GREEN)                      # ground
    for i, hx in enumerate((18, 96, 174)):                   # houses
        c.fill(x + hx, y + 26, 62, h - 40, SAND)
        c.triangle(x + hx - 6, y + 26, x + hx + 31, y + 8,
                   x + hx + 68, y + 26, RED if i != 1 else DARK)
        c.fill(x + hx + 24, y + h - 28, 14, 14, DARK)        # door
    for k in range(4):                                       # smoke
        c.disc(x + 250 - k * 6, y + 8 + k * 7, 6 + k, GREY)
    c.disc(x + 30, y + 14, 10, YELLOW)                       # sun


# ---------------------------------------------------------------- layout
def rule(c, y, thick=3):
    c.hline(24, y, W - 48, INK, thick)


def kicker(c, x, y, s):
    c.text(x, y, s, 2, RED)
    return y + 22


def headline(c, x, y, s, scale, max_width, bold=False):
    for line in wrap(s, max_width, scale):
        c.text(x, y, line, scale, INK, bold=bold)
        y += 11 * scale
    return y


def body(c, x, y, s, max_width, leading=15):
    """Wrapped body text at scale 2; returns the y below the last line."""
    for line in wrap(s, max_width, 2):
        c.text(x, y, line, 2, INK)
        y += leading
    return y


def build():
    c = Canvas(W, H, PAPER)

    # ---- masthead -------------------------------------------------
    c.hline(0, 0, W, INK, 6)
    c.text_centred(W // 2, 22, 'THE WORLD TODAY', 6, INK)
    c.text_centred(W // 2, 78, 'SUNDAY 29 NOVEMBER 2026', 3, RED)
    c.text_centred(W // 2, 104, 'ONE DAY IN FULL  -  WORLD NEWS', 2, GREY)
    rule(c, 126, 4)

    # ---- lead story: Spain votes ----------------------------------
    y = 134
    y = kicker(c, 24, y, 'SPAIN  -  LEAD STORY')
    y = headline(c, 24, y, 'SPAIN VOTES WITH FAR RIGHT EYEING POWER',
                 4, 600)
    body(c, 24, y + 8,
         'Millions voted on Sunday in a snap election. PM Pedro Sanchez '
         'seeks a new term after eight years, but polls tip the '
         'conservative People\'s Party to win most seats. A coalition with '
         'far-right Vox would put the far right in national government '
         'for the first time since Franco.', 596, leading=18)
    draw_ballot(c, 648, 134, 328, 246)
    rule(c, 388, 3)

    # ---- two half-width stories -----------------------------------
    # Pakistan, left half: text left, picture right
    y = 396
    y = kicker(c, 24, y, 'THE GULF')
    y = headline(c, 24, y, 'PAKISTAN SENDS TROOPS TO SAUDI ARABIA',
                 3, 452)
    body(c, 24, y + 4,
         'Pakistan\'s army said troops are deploying to Saudi Arabia under '
         'agreed defence cooperation, as Houthi attacks on the kingdom\'s '
         'oil and economic targets step up.', 300, leading=15)
    draw_convoy(c, 336, 488, 140, 140)
    # Iran, right half
    y2 = 396
    y2 = kicker(c, 512, y2, 'IRAN AND THE US')
    y2 = headline(c, 512, y2, 'IRAN AND US TRADE MESSAGES AS DRONE DOWNED',
                  3, 452)
    body(c, 512, y2 + 4,
         'Tehran and Washington are exchanging messages through Qatar and '
         'Pakistan, an envoy said. Iran said its air defences downed an '
         'enemy reconnaissance drone over the Strait of Hormuz.', 300,
         leading=15)
    draw_strait(c, 824, 488, 140, 140)
    c.vline(500, 396, 244, GREY, 2)
    rule(c, 648, 3)

    # ---- three third-width stories --------------------------------
    # Picture band on top of each column, then kicker, headline, body.
    cols = [
        (24, 'ISRAEL', 'NETANYAHU AND EISENKOT IN UNITY TALKS',
         'Netanyahu met rival Gadi Eisenkot on Sunday, offering him the '
         'first turn as PM in a rotation unity government. Eisenkot gave '
         'Likud 24 hours to commit.', draw_knesset_mini),
        (344, 'BRITAIN', 'UK BENEFITS SYSTEM STILL OFFLINE AFTER ATTACK',
         'The DWP confirmed it was a deliberate cyberattack. Pension, '
         'universal credit and PIP portals stayed down on Sunday, but '
         'payments continue as normal.', draw_computer_mini),
        (664, 'MYANMAR', 'MYANMAR STRIKES KILL 70, TOLL REPORTED SUNDAY',
         'Reports on Sunday put the toll from three days of military '
         'airstrikes at more than 70 dead, hitting a wedding in Shan, a '
         'school in Magway and homes in Rakhine.', draw_village_mini),
    ]
    for x, kick, head, text, pic in cols:
        pic(c, x, 656, 288, 56)
        yy = kicker(c, x, 716, kick)
        yy = headline(c, x, yy, head, 2, 288, bold=True)
        body(c, x, yy + 4, text, 288, leading=14)
    c.vline(332, 656, 228, GREY, 2)
    c.vline(652, 656, 228, GREY, 2)
    rule(c, 892, 3)

    # ---- also today strip -----------------------------------------
    c.text(24, 900, 'ALSO TODAY', 2, RED)
    items = ('CHINA WARNS ON REUNIFICATION AFTER TAIWAN VOTE  |  EIGHT '
             'NATIONS URGE PALESTINIAN ELECTIONS  |  BANGLADESH DEPLOYS '
             'BORDER GUARDS  |  MIKE LOVE DIES AT 85  |  DUTERTE TRIAL '
             'OPENS MONDAY  |  OPENAI COUNTERSUES APPLE')
    yy = 924
    for line in wrap(items, W - 48, 2):
        c.text(24, yy, line, 2, INK)
        yy += 18
    c.hline(0, H - 6, W, INK, 6)
    return c


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    out = Path(out_dir) / 'entry.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    data = png_bytes(build())
    out.write_bytes(data)
    print(f'wrote {out} ({len(data)} bytes)')


if __name__ == '__main__':
    main()
