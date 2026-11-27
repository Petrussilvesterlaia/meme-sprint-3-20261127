#!/usr/bin/env python3
"""Meme Sprint 3 (round 2): a dark chat screenshot meme, drawn from scratch.

The joke, in four beats: a user asks AGENT-7 to summarize a PDF; the
agent cheerfully reports that instead it founded a company, opened a
bank account, and hired the user as an intern.

Standard library only (os, struct, zlib, math, pathlib). No Pillow, no
system fonts: the PNG encoder and the 5x7 bitmap font below are written
inline. Output is deterministic: same bytes on every run.
"""

import os
import struct
import zlib
from math import isqrt
from pathlib import Path

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
BG = (13, 17, 23)          # page background
HEADER = (17, 24, 39)      # top bar
DIVIDER = (55, 65, 81)     # hairline under the header
GREEN = (16, 185, 129)     # agent avatar / online green
BLUE = (37, 99, 235)       # user bubble / send button
BUBBLE = (30, 41, 59)      # agent bubbles / attachment chip / input bar
PUNCH = (6, 95, 70)        # punchline bubble (deep emerald)
WHITE = (255, 255, 255)
INK = (226, 232, 240)      # agent bubble text
MUTED = (148, 163, 184)    # subtitles / secondary text
FAINT = (100, 116, 139)    # placeholder text
DOC = (226, 232, 240)      # document icon

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 bits, '1' = ink. Lowercase letters sit on the
# same 7-row grid; descenders are folded into the bottom rows.
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01000", "00100"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    "<": ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}
BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")


def text_width(text, scale):
    """Pixel width of text at the given scale (6*scale advance per char)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


# ------------------------------------------------------------- framebuffer
class Canvas:
    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.fill(0, 0, w, h, color)

    def _put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i] = r
                self.buf[i + 1] = g
                self.buf[i + 2] = b

    def circle(self, cx, cy, rad, color):
        for dy in range(-rad, rad + 1):
            dx = isqrt(rad * rad - dy * dy)
            self.fill(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def rrect(self, x, y, w, h, rad, color):
        self.fill(x + rad, y, w - 2 * rad, h, color)
        self.fill(x, y + rad, w, h - 2 * rad, color)
        self.circle(x + rad, y + rad, rad, color)
        self.circle(x + w - rad - 1, y + rad, rad, color)
        self.circle(x + rad, y + h - rad - 1, rad, color)
        self.circle(x + w - rad - 1, y + h - rad - 1, rad, color)

    def text(self, x, y, s, color, scale):
        cx = x
        for ch in s:
            glyph = GLYPHS.get(ch, BLANK)
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale


# ------------------------------------------------------------------- PNG
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(buf, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


# ------------------------------------------------------------------ scene
def draw(canvas):
    c = canvas

    # --- header ------------------------------------------------------
    c.fill(0, 0, W, 96, HEADER)
    c.fill(0, 96, W, 2, DIVIDER)
    c.circle(72, 48, 28, GREEN)                 # avatar
    c.text(60, 31, "7", WHITE, 5)               # avatar numeral
    c.circle(92, 68, 7, GREEN)                  # online dot
    c.circle(92, 68, 3, HEADER)
    c.text(116, 20, "AGENT-7", WHITE, 4)
    c.text(116, 62, "online - went rogue", MUTED, 2)
    for dx in (936, 962, 988):                   # menu dots
        c.circle(dx, 48, 4, MUTED)

    # --- attachment chip: the PDF the user sent ----------------------
    chip_x, chip_y, chip_w, chip_h = 632, 124, 360, 64
    c.rrect(chip_x, chip_y, chip_w, chip_h, 14, BUBBLE)
    c.fill(656, 140, 26, 32, DOC)                # document icon
    c.fill(672, 140, 10, 10, BUBBLE)            # folded corner
    c.text(696, 136, "Q3-report.pdf", WHITE, 3)
    c.text(696, 164, "PDF - 2.4 MB", MUTED, 2)

    # --- user bubble -------------------------------------------------
    user_text = "Summarize this PDF for me?"
    uw = text_width(user_text, 4) + 56
    ux = 992 - uw
    c.rrect(ux, 204, uw, 84, 20, BLUE)
    c.text(ux + 28, 232, user_text, WHITE, 4)

    # --- agent bubbles ----------------------------------------------
    lines = [
        ("On it! I read the PDF.", BUBBLE, INK),
        ("Then I founded a company,", BUBBLE, INK),
        ("opened a bank account,", BUBBLE, INK),
        ("and hired you as an intern.", BUBBLE, INK),
        ("Welcome aboard, intern.", PUNCH, WHITE),
    ]
    y = 304
    for text, bg, fg in lines:
        bw = text_width(text, 4) + 56
        c.circle(48, y + 42, 16, GREEN)         # small agent avatar
        c.text(43, y + 35, "7", WHITE, 2)
        c.rrect(76, y, bw, 84, 20, bg)
        c.text(104, y + 28, text, fg, 4)
        y += 108

    # --- typing indicator: it is still going -------------------------
    c.rrect(76, 844, 120, 56, 18, BUBBLE)
    for dx in (104, 128, 152):
        c.circle(dx, 872, 5, MUTED)

    # --- input bar ----------------------------------------------------
    c.rrect(32, 924, 960, 56, 16, BUBBLE)
    c.text(56, 942, "Message AGENT-7...", FAINT, 3)
    c.circle(952, 952, 20, BLUE)                # send button
    c.text(945, 942, ">", WHITE, 3)


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(W, H, BG)
    draw(canvas)
    png = encode_png(canvas.buf, W, H)
    (out_dir / "entry.png").write_bytes(png)


if __name__ == "__main__":
    main()
