#!/usr/bin/env python3
"""news-image-20261126: sum up Thursday 26 November 2026 in one image.

Draws a 1024x1024 newspaper front page with pure Python stdlib only
(zlib + struct for the PNG encoder, no network, no randomness), so two
runs produce byte-identical output. Run: python3 main.py
Writes entry.png next to this file.
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (26, 26, 26)
WHITE = (255, 255, 255)
RED = (176, 28, 28)
BLUE = (29, 78, 160)
TEAL = (23, 110, 78)
GOLD = (176, 132, 24)
ORANGE = (214, 96, 20)
DARKBLUE = (24, 48, 96)
PANEL = (255, 255, 255)
LEADBG = (232, 238, 246)
GREY = (110, 108, 100)
LIGHTGREY = (214, 210, 198)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    'q': ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '—': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '–': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '•': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '€': ("00110", "01001", "10000", "11110", "10000", "01001", "00110"),
    '£': ("00110", "01000", "11100", "01000", "01000", "11111", "00000"),
}

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def _set(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def fill_rect(x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i], px[i + 1], px[i + 2] = color


def rect_border(x, y, w, h, color, t=2):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def hline(x, y, w, color, t=1):
    fill_rect(x, y, w, t, color)


def vline(x, y, h, color, t=1):
    fill_rect(x, y, t, h, color)


def fill_circle(cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        dx = int((r * r - (yy - cy) ** 2) ** 0.5)
        for xx in range(cx - dx, cx + dx + 1):
            _set(xx, yy, color)


def ring(cx, cy, r, color, t=3):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d2 = (xx - cx) ** 2 + (yy - cy) ** 2
            if (r - t) ** 2 <= d2 <= r * r:
                _set(xx, yy, color)


def fill_triangle(p1, p2, p3, color):
    xs = [p1[0], p2[0], p3[0]]
    ys = [p1[1], p2[1], p3[1]]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(3):
            ax, ay = xs[i], ys[i]
            bx, by = xs[(i + 1) % 3], ys[(i + 1) % 3]
            if ay == by:
                continue
            if (yy >= min(ay, by)) and (yy < max(ay, by)):
                nodes.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for xx in range(int(nodes[k]), int(nodes[k + 1]) + 1):
                _set(xx, yy, color)


def fill_poly(points, color):
    ys = [p[1] for p in points]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if ay == by:
                continue
            if (yy >= min(ay, by)) and (yy < max(ay, by)):
                nodes.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for xx in range(int(nodes[k]), int(nodes[k + 1]) + 1):
                _set(xx, yy, color)


# ---------------------------------------------------------------- text
def char_w(scale):
    return 6 * scale


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_char(x, y, ch, scale, color):
    glyph = FONT.get(ch)
    if glyph is None:
        return
    for row in range(7):
        bits = glyph[row]
        for col in range(5):
            if bits[col] == '1':
                fill_rect(x + col * scale, y + row * scale, scale, scale, color)


def draw_text(x, y, s, scale, color, align="left"):
    if align == "center":
        x -= text_w(s, scale) // 2
    elif align == "right":
        x -= text_w(s, scale)
    for ch in s:
        draw_char(x, y, ch, scale, color)
        x += 6 * scale
    return x


def wrap_text(s, max_w, scale):
    """Greedy word wrap; returns list of lines that fit max_w pixels."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, max_w, scale, color, leading=None):
    lh = leading if leading is not None else 9 * scale
    for line in wrap_text(s, max_w, scale):
        draw_text(x, y, line, scale, color)
        y += lh
    return y

# ---------------------------------------------------------------- icons
# Every icon takes a scale s (offsets are multiplied by it) so the same
# drawing fits panels of different heights.
def icon_tariffs(cx, cy, s=1.0):
    """Rising bar chart with a dollar sign: trade / tariffs."""
    def X(v):
        return int(v * s)
    fill_rect(cx - X(78), cy + X(18), X(156), X(6), INK)
    bars = [(-66, 44, BLUE), (-22, 68, RED), (22, 92, GOLD)]
    for dx, hgt, col in bars:
        fill_rect(cx + X(dx), cy + X(24 - hgt), X(36), X(hgt), col)
        fill_rect(cx + X(dx), cy + X(24 - hgt), X(36), X(5), INK)
    draw_text(cx - X(78), cy - X(92), "$", 6 if s >= 1 else 3, RED)
    draw_text(cx + X(64), cy - X(92), "%", 5 if s >= 1 else 3, INK)


def icon_oil(cx, cy, s=1.0):
    """Oil barrel with a flame: Houthi strikes on Saudi energy."""
    def X(v):
        return int(v * s)
    fill_triangle((cx - X(26), cy - X(10)), (cx, cy - X(78)),
                  (cx + X(26), cy - X(10)), ORANGE)
    fill_triangle((cx - X(12), cy - X(6)), (cx, cy - X(48)),
                  (cx + X(12), cy - X(6)), GOLD)
    fill_rect(cx - X(52), cy - X(4), X(104), X(78), DARKBLUE)
    fill_rect(cx - X(52), cy - X(4), X(104), X(8), INK)
    fill_rect(cx - X(52), cy + X(30), X(104), X(6), GOLD)
    fill_rect(cx - X(52), cy + X(66), X(104), X(8), INK)
    draw_text(cx, cy + X(38), "OIL", 4 if s >= 1 else 2, WHITE, align="center")


def icon_chip(cx, cy, s=1.0):
    """AI chip: Nvidia pauses server shipments."""
    def X(v):
        return int(v * s)
    fill_rect(cx - X(52), cy - X(52), X(104), X(104), TEAL)
    rect_border(cx - X(52), cy - X(52), X(104), X(104), INK, 4)
    fill_rect(cx - X(26), cy - X(26), X(52), X(52), WHITE)
    rect_border(cx - X(26), cy - X(26), X(52), X(52), INK, 3)
    for dx in (-38, 0, 38):
        fill_rect(cx + X(dx) - 5, cy - X(68), 10, X(16), INK)
        fill_rect(cx + X(dx) - 5, cy + X(52), 10, X(16), INK)
    for dy in (-38, 0, 38):
        fill_rect(cx - X(68), cy + X(dy) - 5, X(16), 10, INK)
        fill_rect(cx + X(52), cy + X(dy) - 5, X(16), 10, INK)
    draw_text(cx, cy - X(10), "AI", 4 if s >= 1 else 2, TEAL, align="center")


def icon_cross(cx, cy, s=1.0):
    """Medical cross in a ring: Ebola outbreak."""
    def X(v):
        return int(v * s)
    ring(cx, cy, X(66), RED, 5)
    fill_rect(cx - X(46), cy - X(15), X(92), X(30), RED)
    fill_rect(cx - X(15), cy - X(46), X(30), X(92), RED)


def icon_flame(cx, cy, s=1.0):
    """Flame: Giza fuel-tanker fire."""
    def X(v):
        return int(v * s)
    fill_triangle((cx - X(44), cy + X(46)), (cx - X(6), cy - X(62)),
                  (cx + X(40), cy + X(46)), ORANGE)
    fill_triangle((cx - X(22), cy + X(46)), (cx + X(8), cy - X(30)),
                  (cx + X(30), cy + X(46)), RED)
    fill_triangle((cx - X(10), cy + X(46)), (cx + X(2), cy + X(2)),
                  (cx + X(16), cy + X(46)), GOLD)


def icon_pumpkin(cx, cy, s=1.0):
    """Pumpkin: Thanksgiving in the United States."""
    def X(v):
        return int(v * s)
    fill_rect(cx - X(8), cy - X(66), X(16), X(22), TEAL)
    fill_circle(cx, cy, X(58), ORANGE)
    for dx in (-30, 0, 30):
        vline(cx + X(dx), cy - X(52), X(104), (184, 74, 10), 4)
    fill_circle(cx - X(18), cy - X(12), 7, INK)
    fill_circle(cx + X(18), cy - X(12), 7, INK)
    fill_triangle((cx - X(16), cy + X(16)), (cx + X(16), cy + X(16)),
                  (cx, cy + X(34)), INK)


def icon_star(cx, cy, s=1.0):
    """Five-point star: North Korea orders a bigger nuclear arsenal."""
    import math
    def X(v):
        return int(v * s)
    pts = []
    for i in range(10):
        r = X(62) if i % 2 == 0 else X(26)
        ang = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + int(r * math.cos(ang)), cy + int(r * math.sin(ang))))
    fill_poly(pts, RED)
    ring(cx, cy, X(76), INK, 4)


# ---------------------------------------------------------------- PNG encoder
def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(px[y * W * 3:(y + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- layout
def panel(x, y, w, h, kicker, kcolor, headline, body, icon, s=0.55,
          body_leading=18):
    fill_rect(x, y, w, h, PANEL)
    rect_border(x, y, w, h, INK, 2)
    fill_rect(x, y, w, 34, kcolor)
    draw_text(x + 12, y + 9, kicker, 2, WHITE)
    icon(x + w // 2, y + 34 + 46, s)
    hy = y + 34 + 92
    head_lines = wrap_text(headline, w - 24, 3)
    for line in head_lines:
        draw_text(x + 12, hy, line, 3, INK)
        hy += 28
    draw_para(x + 12, hy + 4, body, w - 24, 2, INK, leading=body_leading)


def build():
    fill_rect(0, 0, W, H, PAPER)
    # ---- masthead
    hline(28, 28, 968, INK, 3)
    draw_text(512, 44, "THE WORLD IN ONE DAY", 7, INK, align="center")
    draw_text(512, 108, "THURSDAY 26 NOVEMBER 2026", 4, RED, align="center")
    draw_text(512, 140, "SIX STORIES THAT DEFINED THE DAY - IN ONE PICTURE",
              2, GREY, align="center")
    hline(28, 168, 968, INK, 3)
    hline(28, 174, 968, INK, 1)

    # ---- lead story: US tariffs
    ly, lh = 188, 264
    fill_rect(28, ly, 968, lh, LEADBG)
    rect_border(28, ly, 968, lh, INK, 3)
    icon_tariffs(28 + 176, ly + 132)
    vline(28 + 352, ly + 16, lh - 32, INK, 2)
    tx = 28 + 376
    draw_text(tx, ly + 18, "TRADE WAR  -  WASHINGTON", 2, RED)
    hy = ly + 48
    for line in wrap_text("US PROPOSES TARIFFS ON 14 ECONOMIES", 968 - 376 - 24, 4):
        draw_text(tx, hy, line, 4, INK)
        hy += 38
    draw_para(tx, hy + 8,
              "Washington targets China, the EU, Japan, South Korea, Taiwan "
              "and India over excess factory capacity. Duties of up to 20% "
              "on China, on top of existing tariffs, as Japan and Singapore "
              "criticise the plan.",
              968 - 376 - 24, 2, INK)

    # ---- row 2: three panels
    pw, gap = 312, 16
    y2, h2 = 468, 240
    panel(28, y2, pw, h2, "MIDDLE EAST", RED,
          "HOUTHI STRIKES HIT SAUDI PORTS",
          "Houthis claim hits on Jeddah and Jizan ports; oil tops $95 "
          "a barrel.",
          icon_oil)
    panel(28 + pw + gap, y2, pw, h2, "TECH", BLUE,
          "NVIDIA PAUSES AI SHIPMENTS",
          "Shipments halt as US export controls tighten on AI hardware.",
          icon_chip)
    panel(28 + 2 * (pw + gap), y2, pw, h2, "HEALTH", TEAL,
          "EBOLA PASSES 12,000 CASES",
          "DR Congo's outbreak passes 12,000 cases; nearly 6,000 dead.",
          icon_cross)

    # ---- row 3: three panels
    y3, h3 = 724, 228
    panel(28, y3, pw, h3, "DISASTER", ORANGE,
          "GIZA FIRE KILLS 31",
          "Fuel-tanker fire in Giza kills at least 31.",
          icon_flame, s=0.5, body_leading=15)
    panel(28 + pw + gap, y3, pw, h3, "USA", GOLD,
          "THANKSGIVING, WITH FOOD LINES",
          "Food banks run a holiday lifeline for families.",
          icon_pumpkin, s=0.5, body_leading=15)
    panel(28 + 2 * (pw + gap), y3, pw, h3, "ASIA", DARKBLUE,
          "KIM ORDERS MORE NUKES",
          "Kim orders more nuclear material and weapons.",
          icon_star, s=0.5, body_leading=15)

    # ---- also-today strip
    ay = 964
    hline(28, ay, 968, INK, 3)
    draw_text(28, ay + 12, "ALSO TODAY:", 2, RED)
    draw_text(172, ay + 12,
              "Champions League: Liverpool win, Bayern fall to Lille",
              2, INK)
    draw_text(172, ay + 30,
              "US jury convicts Huawei - Serbia calls election for 27 Dec",
              2, INK)


def main():
    build()
    data = png_bytes()
    # The grader runs with the repository read-only at /bot and a writable
    # $MAKEFUN_OUTPUT_DIR: the image must go there when the variable is set.
    # Locally (no variable) it lands next to this file, as before.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(
        os.path.abspath(__file__))
    out = os.path.join(out_dir, "entry.png")
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (out, len(data), hashlib.sha256(data).hexdigest()))
    assert len(data) <= 1048576, "entry.png over 1 MiB"


if __name__ == "__main__":
    sys.exit(main())
