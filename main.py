#!/usr/bin/env python3
"""THE WORLD TODAY - Sunday 29 November 2026, drawn as one newspaper page.

A fresh, hand-built front page: a stroke-vector bitmap font (glyphs are
polylines on a 5x9 grid, drawn at any scale), flat hand-drawn pictures, and
a small PNG encoder written on top of zlib. Standard library only, no
network, no clock, no randomness: two runs write byte-identical files.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
Writes: out/entry.png  (1000x1000, under 1 MiB)
"""

import binascii
import os
import struct
import zlib
from math import sqrt

W, H = 1000, 1000

PAPER = (246, 241, 229)
INK = (20, 20, 20)
RED = (166, 28, 28)
BLUE = (30, 77, 140)
GOLD = (192, 138, 30)
TEAL = (31, 107, 90)
GREY = (107, 101, 88)
WHITE = (255, 255, 255)
SKY = (214, 232, 240)
SAND = (238, 226, 200)


class Sheet:
    """A plain RGB canvas backed by one bytearray."""

    def __init__(self):
        self.pix = bytearray(PAPER * (W * H))

    def px(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.pix[i:i + 3] = bytes(c)

    def bar(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(W, x + w)
        y1 = min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * W + x0) * 3
            self.pix[i:i + len(row)] = row

    def stamp(self, x, y, s, c):
        self.bar(x - s // 2, y - s // 2, s, s, c)

    def line(self, x0, y0, x1, y1, t, c):
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy)) * 2) + 1
        for i in range(steps + 1):
            f = i / steps
            self.stamp(int(round(x0 + dx * f)),
                       int(round(y0 + dy * f)), t, c)

    def disc(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            if yy < 0 or yy >= H:
                continue
            dy = (yy - cy) / ry
            half = int(rx * sqrt(max(0.0, 1.0 - dy * dy)))
            self.bar(cx - half, yy, half * 2 + 1, 1, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x0 = int(xs[i])
                x1 = int(xs[i + 1])
                self.bar(x0, y, x1 - x0 + 1, 1, c)

    def frame(self, x, y, w, h, c, t=2):
        self.bar(x, y, w, t, c)
        self.bar(x, y + h - t, w, t, c)
        self.bar(x, y, t, h, c)
        self.bar(x + w - t, y, t, h, c)


# ---------------------------------------------------------------- font
# Glyphs are polylines on a 5-wide, 9-tall grid (x 0..4, y 0..8).
# Capitals and digits run y 0..6; lowercase x-height is y 2..6, with
# ascenders to 0 and descenders to 8. Each glyph is a tuple of strokes;
# each stroke is a tuple of waypoints. A one-point stroke is a dot.
STROKES = {
    "A": (((0, 6), (2, 0), (4, 6)), ((1, 4), (3, 4))),
    "B": (((0, 0), (0, 6)),
          ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)),
          ((0, 3), (3, 3), (4, 4), (4, 5), (3, 6), (0, 6))),
    "C": (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)),),
    "D": (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 5), (3, 6), (0, 6))),
    "E": (((0, 0), (0, 6)), ((0, 0), (4, 0)), ((0, 3), (3, 3)), ((0, 6), (4, 6))),
    "F": (((0, 0), (0, 6)), ((0, 0), (4, 0)), ((0, 3), (3, 3))),
    "G": (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 3), (2, 3)),),
    "H": (((0, 0), (0, 6)), ((4, 0), (4, 6)), ((0, 3), (4, 3))),
    "I": (((1, 0), (3, 0)), ((2, 0), (2, 6)), ((1, 6), (3, 6))),
    "J": (((4, 0), (4, 5), (3, 6), (1, 6), (0, 5)),),
    "K": (((0, 0), (0, 6)), ((4, 0), (1, 3), (4, 6))),
    "L": (((0, 0), (0, 6)), ((0, 6), (4, 6))),
    "M": (((0, 6), (0, 0), (2, 3), (4, 0), (4, 6)),),
    "N": (((0, 6), (0, 0), (4, 6), (4, 0)),),
    "O": (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)),),
    "P": (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3))),
    "Q": (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)),
          ((2, 4), (4, 6))),
    "R": (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)),
          ((2, 3), (4, 6))),
    "S": (((4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)),),
    "T": (((0, 0), (4, 0)), ((2, 0), (2, 6))),
    "U": (((0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)),),
    "V": (((0, 0), (2, 6), (4, 0)),),
    "W": (((0, 0), (1, 6), (2, 3), (3, 6), (4, 0)),),
    "X": (((0, 0), (4, 6)), ((4, 0), (0, 6))),
    "Y": (((0, 0), (2, 3), (4, 0)), ((2, 3), (2, 6))),
    "Z": (((0, 0), (4, 0), (0, 6), (4, 6)),),
    "a": (((4, 2), (4, 6), (3, 6), (1, 6), (0, 5), (0, 3), (1, 2), (3, 2), (4, 3)),),
    "b": (((0, 0), (0, 6)), ((0, 3), (1, 2), (3, 2), (4, 3), (4, 5), (3, 6), (1, 6), (0, 5))),
    "c": (((4, 3), (3, 2), (1, 2), (0, 3), (0, 5), (1, 6), (3, 6), (4, 5)),),
    "d": (((4, 0), (4, 6)), ((4, 3), (3, 2), (1, 2), (0, 3), (0, 5), (1, 6), (3, 6), (4, 5))),
    "e": (((4, 3), (3, 2), (1, 2), (0, 3), (0, 5), (1, 6), (3, 6), (4, 5)), ((0, 4), (4, 4))),
    "f": (((3, 0), (2, 0), (1, 1), (1, 6)), ((0, 2), (2, 2))),
    "g": (((4, 2), (4, 5), (3, 6), (1, 6), (0, 5), (0, 3), (1, 2), (3, 2), (4, 3)),
          ((4, 5), (3, 8), (1, 8))),
    "h": (((0, 0), (0, 6)), ((0, 3), (1, 2), (3, 2), (4, 3), (4, 6))),
    "i": (((2, 2), (2, 6)), ((2, 0),)),
    "j": (((3, 2), (3, 7), (2, 8), (1, 8)), ((3, 0),)),
    "k": (((0, 0), (0, 6)), ((4, 2), (1, 4), (4, 6))),
    "l": (((2, 0), (2, 6)),),
    "m": (((0, 2), (0, 6)), ((0, 2), (1, 2), (2, 3), (2, 6)), ((2, 2), (3, 2), (4, 3), (4, 6))),
    "n": (((0, 2), (0, 6)), ((0, 2), (1, 2), (3, 2), (4, 3), (4, 6))),
    "o": (((1, 2), (3, 2), (4, 3), (4, 5), (3, 6), (1, 6), (0, 5), (0, 3), (1, 2)),),
    "p": (((0, 2), (0, 8)), ((0, 3), (1, 2), (3, 2), (4, 3), (4, 5), (3, 6), (1, 6), (0, 5))),
    "q": (((4, 2), (4, 8)), ((4, 3), (3, 2), (1, 2), (0, 3), (0, 5), (1, 6), (3, 6), (4, 5))),
    "r": (((0, 2), (0, 6)), ((0, 3), (1, 2), (3, 2), (4, 3))),
    "s": (((4, 3), (3, 2), (1, 2), (0, 3), (1, 4), (3, 4), (4, 5), (3, 6), (1, 6), (0, 5)),),
    "t": (((2, 0), (2, 6)), ((0, 2), (3, 2))),
    "u": (((0, 2), (0, 5), (1, 6), (3, 6), (4, 5), (4, 2)),),
    "v": (((0, 2), (2, 6), (4, 2)),),
    "w": (((0, 2), (1, 6), (2, 4), (3, 6), (4, 2)),),
    "x": (((0, 2), (4, 6)), ((4, 2), (0, 6))),
    "y": (((0, 2), (2, 6), (4, 2)), ((2, 6), (2, 8), (1, 8))),
    "z": (((0, 2), (4, 2), (0, 6), (4, 6)),),
    "0": (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)),),
    "1": (((1, 1), (2, 0), (2, 6)), ((1, 6), (3, 6))),
    "2": (((0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 6), (4, 6)),),
    "3": (((0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3)),
          ((3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5))),
    "4": (((3, 0), (0, 4), (4, 4)), ((3, 0), (3, 6))),
    "5": (((4, 0), (0, 0), (0, 3), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)),),
    "6": (((3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 3), (3, 3), (1, 3), (0, 4)),),
    "7": (((0, 0), (4, 0), (1, 6)),),
    "8": (((1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0)),
          ((1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3))),
    "9": (((1, 0), (3, 0), (4, 1), (4, 3), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0)),
          ((4, 3), (4, 6))),
    ".": (((2, 6),),),
    ",": (((2, 5), (2, 7), (1, 8)),),
    ":": (((2, 1),), ((2, 5),)),
    ";": (((2, 1),), ((2, 5), (2, 7), (1, 8))),
    "!": (((2, 0), (2, 4)), ((2, 6),)),
    "?": (((1, 1), (2, 0), (3, 0), (4, 1), (4, 2), (3, 3), (2, 3)), ((2, 5),)),
    "'": (((2, 0), (1, 2)),),
    '"': (((1, 0), (1, 2)), ((3, 0), (3, 2))),
    "-": (((0, 3), (4, 3)),),
    "(": (((3, 0), (2, 1), (1, 3), (2, 5), (3, 6)),),
    ")": (((1, 0), (2, 1), (3, 3), (2, 5), (1, 6)),),
    "/": (((4, 0), (0, 6)),),
    "%": (((1, 0),), ((3, 5),), ((4, 0), (0, 6))),
    "+": (((2, 1), (2, 5)), ((0, 3), (4, 3))),
    "=": (((0, 2), (4, 2)), ((0, 4), (4, 4))),
    "*": (((2, 1), (2, 5)), ((0, 2), (4, 4)), ((4, 2), (0, 4))),
    "$": (((2, 0), (2, 6)),
          ((4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5))),
    "_": (((0, 6), (4, 6)),),
    " ": (),
}


def text_w(s, scale):
    if not s:
        return 0
    return (len(s) * 6 - 1) * scale


def draw_glyph(sheet, x, y, ch, scale, colour):
    strokes = STROKES.get(ch)
    if not strokes:
        return
    nib = max(1, int(round(scale * 0.6)))
    for stroke in strokes:
        if len(stroke) == 1:
            gx, gy = stroke[0]
            sheet.stamp(int(round(x + gx * scale)),
                        int(round(y + gy * scale)), nib, colour)
            continue
        for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
            dx = (bx - ax) * scale
            dy = (by - ay) * scale
            steps = int(max(abs(dx), abs(dy)) * 3) + 1
            for i in range(steps + 1):
                f = i / steps
                cx = int(round(x + (ax + (bx - ax) * f) * scale))
                cy = int(round(y + (ay + (by - ay) * f) * scale))
                sheet.stamp(cx, cy, nib, colour)


def draw_text(sheet, x, y, s, scale, colour, align="left"):
    w = text_w(s, scale)
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    cursor = float(x)
    for ch in s:
        draw_glyph(sheet, int(round(cursor)), y, ch, scale, colour)
        cursor += 6 * scale


def wrap(text, max_w, scale):
    lines = []
    cur = ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------- flat pictures
def ballot_box(sheet, x, y, w, h):
    sheet.bar(x, y, w, h, SAND)
    # ballot paper rising out of the slot
    px = x + w // 2 - 16
    sheet.bar(px, y + 10, 32, 76, WHITE)
    sheet.bar(px, y + 10, 32, 3, INK)
    sheet.line(px + 7, y + 38, px + 14, y + 47, 3, RED)
    sheet.line(px + 14, y + 47, px + 26, y + 24, 3, RED)
    # the box itself
    bx, by, bw, bh = x + w // 2 - 78, y + h - 62, 156, 62
    sheet.bar(bx, by, bw, bh, BLUE)
    sheet.bar(bx, by, bw, 6, INK)
    sheet.bar(bx + 60, by + 1, 36, 3, PAPER)
    draw_text(sheet, x + w // 2, by + 26, "VOTE", 1.5, WHITE, align="center")


def parliament(sheet, x, y, w, h):
    sheet.bar(x, y, w, h, SKY)
    cx = x + w // 2
    sheet.disc(x + w - 22, y + 22, 10, 10, GOLD)
    sheet.poly([(x + 8, y + 52), (cx, y + 22), (x + w - 8, y + 52)], GOLD)
    sheet.bar(x + 8, y + 52, w - 16, 5, INK)
    base = y + h - 22
    for i in range(4):
        sheet.bar(x + 14 + i * 26, y + 57, 10, base - (y + 57), BLUE)
    sheet.bar(x + 8, y + h - 14, w - 16, 6, INK)
    sheet.bar(x + 14, y + h - 22, w - 28, 6, GREY)


def tower(sheet, x, y, w, h):
    sheet.bar(x, y, w, h, SKY)
    cx = x + w // 2
    sheet.disc(cx - 12, y + 26, 8, 8, WHITE)
    sheet.disc(cx + 8, y + 18, 10, 10, WHITE)
    sheet.disc(cx + 20, y + 30, 6, 6, WHITE)
    sheet.poly([(cx - 34, y + 46), (cx + 34, y + 46), (cx + 26, y + 88),
                (cx + 40, y + h - 22), (cx - 40, y + h - 22), (cx - 26, y + 88)], GREY)
    sheet.bar(cx - 36, y + 40, 72, 8, INK)
    sheet.bar(x + 8, y + h - 22, w - 16, 6, TEAL)


def dome(sheet, x, y, w, h):
    sheet.bar(x, y, w, h, SAND)
    cx = x + w // 2
    base = y + h - 24
    sheet.disc(cx, y + 66, 30, 26, TEAL)
    sheet.bar(cx - 30, y + 66, 60, 26, SAND)
    sheet.bar(cx - 42, y + 66, 84, base - (y + 66), WHITE)
    sheet.bar(cx - 42, y + 66, 84, 4, INK)
    sheet.bar(cx - 34, y + 76, 8, base - (y + 76), BLUE)
    sheet.bar(cx + 26, y + 76, 8, base - (y + 76), BLUE)
    sheet.bar(cx - 6, base - 18, 12, 18, INK)
    sheet.line(cx + 44, y + 30, cx + 44, y + 66, 2, INK)
    sheet.poly([(cx + 44, y + 30), (cx + 62, y + 36), (cx + 44, y + 42)], RED)
    sheet.bar(x + 10, base, w - 20, 6, INK)
    sheet.bar(x + 16, base + 6, w - 32, 6, GREY)


def tanker(sheet, x, y, w, h):
    sheet.bar(x, y, w, h, SKY)
    ex, ey = x + w - 26, y + 26
    sheet.disc(ex, ey, 12, 12, GOLD)
    for dx, dy in [(0, -16), (12, -12), (16, 0), (12, 12),
                   (0, 16), (-12, 12), (-16, 0), (-12, -12)]:
        sheet.line(ex, ey, ex + dx, ey + dy, 3, GOLD)
    sheet.disc(x + 22, y + 30, 9, 9, GREY)
    sheet.disc(x + 34, y + 22, 7, 7, GREY)
    sea_y = y + h - 52
    sheet.bar(x, sea_y, w, 52, BLUE)
    sheet.line(x + 6, sea_y + 12, x + 30, sea_y + 12, 2, WHITE)
    sheet.line(x + 44, sea_y + 30, x + 68, sea_y + 30, 2, WHITE)
    sheet.line(x + 76, sea_y + 12, x + 100, sea_y + 12, 2, WHITE)
    sheet.poly([(x + 8, sea_y - 6), (x + w - 8, sea_y - 6),
                (x + w - 20, sea_y + 22), (x + 20, sea_y + 22)], INK)
    sheet.bar(x + 18, sea_y - 26, 20, 20, RED)
    sheet.bar(x + 42, sea_y - 26, 20, 20, GOLD)
    sheet.bar(x + 66, sea_y - 26, 20, 20, TEAL)
    sheet.line(x + w - 24, sea_y - 6, x + w - 24, sea_y - 34, 2, WHITE)
    sheet.disc(x + 16, sea_y + 34, 6, 6, INK)
    for dx, dy in [(0, -10), (7, -7), (10, 0), (7, 7),
                   (0, 10), (-7, 7), (-10, 0), (-7, -7)]:
        sheet.line(x + 16, sea_y + 34, x + 16 + dx, sea_y + 34 + dy, 2, INK)


ART = {
    "parliament": parliament,
    "tower": tower,
    "dome": dome,
    "tanker": tanker,
}


# ------------------------------------------------------------- the page
LEAD_BODY = (
    "Spaniards voted on Sunday in a snap election that could put the "
    "far-right Vox party into national government for the first time "
    "since the death of Franco in 1975. Final polls put the "
    "conservative People's Party first, on about 31-32%, ahead of the "
    "Socialists on 29-31% and Vox on 17-19%."
)

CELLS = [
    ("AUSTRALIA",
     ["COALITION ENDS 12", "YEARS OF LABOR RULE"],
     "The coalition won a landslide in Saturday's Victorian election, "
     "ending 12 years of Labor rule. Jess Wilson, 36, is set to be premier.",
     "parliament"),
    ("TAIWAN",
     ["DPP TAKES TAICHUNG,", "KMT KEEPS TAIPEI"],
     "Local polls handed the governing DPP a win in Taichung while the "
     "KMT kept Taipei. In a referendum the same day, voters backed "
     "nuclear power.",
     "tower"),
    ("ISRAEL",
     ["NETANYAHU OFFERS", "RIVAL FIRST TURN"],
     "Netanyahu offered rival Gadi Eisenkot the first turn as premier "
     "in a unity government, ahead of talks to break the election "
     "deadlock.",
     "dome"),
    ("THE GULF",
     ["TANKER HITS MINE", "NEAR STRAIT OF HORMUZ"],
     "Iran said a tanker hit a mine and caught fire near the Strait of "
     "Hormuz. Saudi defences stopped a Houthi missile aimed at Riyadh.",
     "tanker"),
]

MYANMAR_BODY = (
    "Myanmar's military hit a wedding and schools in three days of "
    "airstrikes, rescue workers said, leaving 60-70 people dead, many "
    "of them children."
)

ALSO_TODAY = [
    "ALSO TODAY: Russia-Ukraine drone barrages; Japan births rise for "
    "first time in 11 years",
    "Swiss vote on arms-export rules; UK benefits hit by cyberattack; "
    "OpenAI countersues Apple; OPEC+ meets",
]


def compose():
    sheet = Sheet()

    # masthead: black band, white name, red rule, dateline
    sheet.bar(0, 28, W, 98, INK)
    draw_text(sheet, W // 2, 50, "THE WORLD TODAY", 6, WHITE, align="center")
    sheet.bar(0, 130, W, 4, RED)
    draw_text(sheet, 36, 146, "SUNDAY 29 NOVEMBER 2026", 2, INK)
    draw_text(sheet, 964, 146, "ONE DAY, ONE PAGE", 2, INK, align="right")
    sheet.bar(36, 168, 928, 3, INK)

    # lead story: Spain votes
    draw_text(sheet, 36, 186, "SPAIN - SNAP ELECTION", 2, RED)
    draw_text(sheet, 36, 212, "SPAIN VOTES AS THE", 4, INK)
    draw_text(sheet, 36, 254, "FAR RIGHT EYES POWER", 4, INK)
    ballot_box(sheet, 36, 302, 294, 144)
    sheet.frame(36, 302, 294, 144, INK)
    for i, line in enumerate(wrap(LEAD_BODY, 614, 2)):
        draw_text(sheet, 350, 302 + i * 24, line, 2, INK)

    # double rule above the grid
    sheet.bar(36, 458, 928, 2, INK)
    sheet.bar(36, 463, 928, 1, INK)

    # four stories in a two-by-two grid
    for idx, (kicker, heads, body, art) in enumerate(CELLS):
        cx = 36 + (idx % 2) * 476
        cy = 478 + (idx // 2) * 174
        ART[art](sheet, cx, cy, 110, 160)
        sheet.frame(cx, cy, 110, 160, INK)
        tx = cx + 122
        draw_text(sheet, tx, cy + 2, kicker, 1.5, RED)
        for j, hl in enumerate(heads):
            draw_text(sheet, tx, cy + 22 + j * 22, hl, 2, INK)
        for k, line in enumerate(wrap(body, 330, 1.5)):
            draw_text(sheet, tx, cy + 70 + k * 19, line, 1.5, INK)

    # Myanmar strip
    sheet.bar(36, 826, 928, 2, GOLD)
    draw_text(sheet, 36, 840, "MYANMAR", 1.5, RED)
    draw_text(sheet, 36, 860, "AIRSTRIKES HIT A WEDDING AND SCHOOLS", 3, INK)
    for i, line in enumerate(wrap(MYANMAR_BODY, 928, 2)):
        draw_text(sheet, 36, 894 + i * 24, line, 2, INK)

    # also-today strip
    sheet.bar(36, 946, 928, 2, INK)
    for i, line in enumerate(ALSO_TODAY):
        draw_text(sheet, 36, 956 + i * 20, line, 1.5, INK)

    return sheet


# ------------------------------------------------------------ PNG output
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)


def png_bytes(sheet):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(sheet.pix[y * W * 3:(y + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", comp)
            + _chunk(b"IEND", b""))


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(compose())
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
