#!/usr/bin/env python3
"""Night Shift Operator: retro-futuristic mission patch -- make.fun entry.

Brief (from RULES.txt, judge order):
  1. Original high-contrast retro-futuristic mission patch for an
     autonomous night-shift AI operator, in a style of its own.
  2. Visual clarity: emblem reads at sleeve-patch size.
  3. Composition: one focal point, deliberate balance, nothing crowded.
  4. Legibility: lettering crisp and correctly spelled.
  5. Memorable style: recognisable again, worth putting on a wall.

Concept: the operator plugs the night in. A cream robot in profile,
wearing a teal telephone headset with a mic boom, pushes a coral
switchboard plug into a glowing socket on a big crescent moon. A rotary
dial on its chest says "operator" without a word; the curved patch
lettering (NIGHT SHIFT / OPERATOR) is typeset by the program itself
with a hand-drawn stroke font, so every letter is exact. Three bold
four-point stars and a five-colour screen-print palette (navy, cream,
coral, amber, teal) carry the retro-futuristic space-agency look.

Three generated concept variants were compared before building (front
robot head, mechanical owl, switchboard robot); the switchboard robot
won on memorability and story while keeping thumbnail clarity, and this
program redraws that idea as clean vector shapes -- no bitmap is
embedded, no font file is read.

Zero dependencies: a small supersampled scanline rasteriser plus a
hand-rolled PNG encoder (zlib + CRC32). Deterministic, no network, no
input files. Writes /output/entry.png (1024x1024, under the 1 MiB gate).

thinking_revised (second pass after rendering v1 and viewing it at
1024px and at 160px patch size):
  - v1 put "03:00" on the bottom arc with zero spread, so all five
    glyphs stacked into one red blob between R and A -- a legibility
    failure on criterion 4. The time now sits as straight lettering in
    the empty navy field under the cable, where it reads cleanly.
  - The head floated above the torso with a navy gap at the jaw; a
    teal neck post now joins helmet to collar.
  - The far arm read as a stray cream blob against the torso; it is
    now a shaded sleeve with a clear teal cuff, set further left.
  - The cable ended in mid-air over the hem; it now terminates in a
    coral socket dot on the torso, closing the circuit visually:
    operator -> plug -> moon -> cable -> operator.
  - Kept from v1 because the thumbnail proved them: the huge ear-cup
    target, the single amber visor slot, the moon's sharp top horn,
    and the wide-tracked curved lettering.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2                      # supersample factor, downsampled at the end
OUT = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))

# Five-colour screen-print palette, plus two tints for modelling.
NAVY = (10, 38, 74)
NAVY_DEEP = (6, 26, 54)
CREAM = (246, 231, 196)
CREAM_SHADE = (222, 199, 152)
CORAL = (238, 76, 60)
CORAL_DARK = (196, 52, 42)
AMBER = (245, 166, 35)
TEAL = (18, 116, 128)
TEAL_DARK = (10, 78, 94)
INK = (8, 30, 58)

# Frame buffer at supersampled resolution.
BW, BH = W * SS, H * SS
buf = bytearray(BW * BH * 3)


def _span(y, x0, x1, colour):
    """Fill one horizontal run on supersampled row y."""
    if y < 0 or y >= BH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(BW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    row = y * BW * 3
    r, g, b = colour
    for x in range(x0, x1 + 1):
        i = row + x * 3
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b


def rect(x0, y0, x1, y1, colour):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, colour)


def ellipse(cx, cy, rx, ry, colour):
    """Filled ellipse by row spans (exact half-width per row)."""
    y_lo = int(math.floor((cy - ry) * SS))
    y_hi = int(math.ceil((cy + ry) * SS))
    for y in range(y_lo, y_hi + 1):
        dy = ((y + 0.5) / SS - cy) / ry
        if abs(dy) >= 1.0:
            continue
        half = rx * math.sqrt(1.0 - dy * dy)
        _span(y, (cx - half) * SS, (cx + half) * SS, colour)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def ring(cx, cy, r_out, r_in, colour):
    """Full annulus: outer disc rows minus the inner disc span."""
    y_lo = int(math.floor((cy - r_out) * SS))
    y_hi = int(math.ceil((cy + r_out) * SS))
    for y in range(y_lo, y_hi + 1):
        yy = (y + 0.5) / SS - cy
        if abs(yy) >= r_out:
            continue
        half_out = math.sqrt(r_out * r_out - yy * yy)
        if abs(yy) < r_in:
            half_in = math.sqrt(r_in * r_in - yy * yy)
            _span(y, (cx - half_out) * SS, (cx - half_in) * SS, colour)
            _span(y, (cx + half_in) * SS, (cx + half_out) * SS, colour)
        else:
            _span(y, (cx - half_out) * SS, (cx + half_out) * SS, colour)


def polygon(points, colour):
    """Scanline polygon fill (even-odd), points in 1024-space."""
    pts = [(x * SS, y * SS) for x, y in points]
    y_lo = max(0, int(math.floor(min(p[1] for p in pts))))
    y_hi = min(BH - 1, int(math.ceil(max(p[1] for p in pts))))
    n = len(pts)
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        nodes = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(y, nodes[i], nodes[i + 1], colour)


def thick_line(x0, y0, x1, y1, width, colour):
    """Capsule: offset quad plus round caps."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], colour)
    circle(x0, y0, width / 2, colour)
    circle(x1, y1, width / 2, colour)


def polyline(points, width, colour):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        thick_line(x0, y0, x1, y1, width, colour)


def arc_band(cx, cy, r_out, r_in, a0, a1, colour):
    """Annular sector between angles a0..a1 (degrees, 0 = east, CW)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    outer = [(cx + r_out * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
              cy + r_out * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
             for i in range(steps + 1)]
    inner = [(cx + r_in * math.cos(math.radians(a1 - (a1 - a0) * i / steps)),
              cy + r_in * math.sin(math.radians(a1 - (a1 - a0) * i / steps)))
             for i in range(steps + 1)]
    polygon(outer + inner, colour)


def crescent(cx, cy, r, bite_cx, bite_cy, bite_r, colour):
    """Disc with an offset disc bitten out, row span by row span."""
    y_lo = int(math.floor((cy - r) * SS))
    y_hi = int(math.ceil((cy + r) * SS))
    for y in range(y_lo, y_hi + 1):
        yy = (y + 0.5) / SS
        dy = yy - cy
        if abs(dy) >= r:
            continue
        half = math.sqrt(r * r - dy * dy)
        left, right = cx - half, cx + half
        bdy = yy - bite_cy
        if abs(bdy) < bite_r:
            bhalf = math.sqrt(bite_r * bite_r - bdy * bdy)
            b_left, b_right = bite_cx - bhalf, bite_cx + bhalf
            if b_left > left:
                _span(y, left * SS, min(b_left, right) * SS, colour)
            if b_right < right:
                _span(y, max(b_right, left) * SS, right * SS, colour)
        else:
            _span(y, left * SS, right * SS, colour)


def star4(cx, cy, r, colour, waist=0.22):
    """Four-point sparkle star, the retro space-agency kind."""
    pts = []
    for i in range(8):
        ang = math.radians(-90 + i * 45)
        rad = r if i % 2 == 0 else r * waist
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, colour)


def rounded_rect(x0, y0, x1, y1, r, colour):
    rect(x0 + r, y0, x1 - r, y1, colour)
    rect(x0, y0 + r, x1, y1 - r, colour)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, colour)


# --- Hand-drawn stroke font -------------------------------------------------
# Each glyph: list of strokes, each stroke a list of (x, y) in a unit box,
# x right, y down. Only the letters the patch needs, drawn bold and simple
# so they survive at sleeve size.
GLYPHS = {
    "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)], [(0.15, 1), (0.85, 1)]],
    "G": [[(0.95, 0.25), (0.7, 0.02), (0.3, 0.02), (0.05, 0.3), (0.05, 0.72),
           (0.3, 0.98), (0.72, 0.98), (0.97, 0.78), (0.97, 0.55), (0.55, 0.55)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    "S": [[(0.92, 0.18), (0.65, 0.0), (0.3, 0.02), (0.08, 0.22), (0.12, 0.42),
           (0.45, 0.52), (0.85, 0.6), (0.92, 0.8), (0.68, 1.0), (0.3, 0.98),
           (0.08, 0.84)]],
    "F": [[(0.95, 0), (0.05, 0), (0.05, 1)], [(0.05, 0.48), (0.75, 0.48)]],
    "O": [[(0.28, 0), (0.72, 0), (0.98, 0.28), (0.98, 0.72), (0.72, 1),
           (0.28, 1), (0.02, 0.72), (0.02, 0.28), (0.28, 0)]],
    "P": [[(0.05, 1), (0.05, 0), (0.68, 0), (0.95, 0.22), (0.95, 0.42),
           (0.68, 0.58), (0.05, 0.58)]],
    "E": [[(0.92, 0), (0.05, 0), (0.05, 1), (0.92, 1)],
          [(0.05, 0.5), (0.72, 0.5)]],
    "R": [[(0.05, 1), (0.05, 0), (0.68, 0), (0.95, 0.22), (0.95, 0.42),
           (0.68, 0.58), (0.05, 0.58)], [(0.5, 0.58), (0.97, 1)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.22, 0.68), (0.78, 0.68)]],
    "0": [[(0.3, 0), (0.7, 0), (0.95, 0.3), (0.95, 0.7), (0.7, 1),
           (0.3, 1), (0.05, 0.7), (0.05, 0.3), (0.3, 0)]],
    "3": [[(0.15, 0.12), (0.45, 0), (0.8, 0.08), (0.9, 0.3), (0.7, 0.48),
           (0.45, 0.5)], [(0.45, 0.5), (0.72, 0.54), (0.92, 0.72),
           (0.8, 0.94), (0.45, 1), (0.15, 0.88)]],
    ":": [],
    " ": [],
}


def arc_text(text, cx, cy, radius, centre_deg, spread_deg, height,
             colour, flip=False, stroke=10.0):
    """Lettering on a circular arc. Top text: letter tops point outward.
    Bottom text (flip): tops point to the centre, reading left to right."""
    n = len(text)
    width = height * 0.72
    for i, ch in enumerate(text):
        frac = 0.0 if n == 1 else i / (n - 1) - 0.5
        theta = math.radians(centre_deg + (-frac if flip else frac) * spread_deg)
        radial = (math.cos(theta), math.sin(theta))
        if flip:
            right = (math.sin(theta), -math.cos(theta))
        else:
            right = (-math.sin(theta), math.cos(theta))

        def place(lx, ly):
            # ly 0 = letter top. Top text: top is outward (+radius).
            # Bottom text: top is inward (-radius).
            lift = (0.5 - ly) * height if not flip else (ly - 0.5) * height
            rr = radius + lift
            side = (lx - 0.5) * width
            return (cx + radial[0] * rr + right[0] * side,
                    cy + radial[1] * rr + right[1] * side)

        if ch == ":":
            for ly in (0.3, 0.72):
                px, py = place(0.5, ly)
                circle(px, py, stroke * 0.62, colour)
            continue
        for stroke_pts in GLYPHS[ch]:
            pts = [place(lx, ly) for lx, ly in stroke_pts]
            polyline(pts, stroke, colour)


def straight_text(text, cx, cy, height, colour, stroke=6.0):
    """Centred straight lettering with the same stroke font."""
    width = height * 0.72
    step = width * 1.28
    x = cx - step * (len(text) - 1) / 2
    for ch in text:
        if ch == ":":
            for ly in (0.3, 0.72):
                circle(x, cy + (ly - 0.5) * height, stroke * 0.62, colour)
        else:
            for stroke_pts in GLYPHS[ch]:
                pts = [(x + (lx - 0.5) * width, cy + (ly - 0.5) * height)
                       for lx, ly in stroke_pts]
                polyline(pts, stroke, colour)
        x += step


def draw_patch():
    cx = cy = 512

    # Ground: deep navy, with a whisper of screen-print halftone dots.
    rect(0, 0, W, H, NAVY_DEEP)
    for gy in range(28, H, 56):
        for gx in range(28 + (28 if (gy // 56) % 2 else 0), W, 56):
            if math.hypot(gx - cx, gy - cy) > 500:
                circle(gx, gy, 3.2, (16, 48, 88))

    # Inner field of the patch.
    circle(cx, cy, 412, NAVY)
    # Faint orbit ring behind the scene, broken by the moon later.
    ring(cx, cy, 372, 366, (28, 74, 116))

    # --- Stars (drawn early, moon and robot overlap them) ---
    star4(512, 218, 58, CORAL)
    star4(652, 196, 44, AMBER)
    star4(782, 292, 26, CREAM)
    star4(238, 252, 24, AMBER)
    circle(408, 176, 6, CREAM)
    circle(742, 168, 5, CREAM)
    circle(196, 392, 5, CREAM)

    # --- Crescent moon switchboard, right side ---
    # Teal shadow crescent offset down-right, then the cream moon.
    crescent(706, 512, 238, 622, 468, 212, TEAL_DARK)
    crescent(692, 496, 238, 608, 452, 212, CREAM)
    # Socket lamps down the moon's belly.
    for sx, sy in ((756, 388), (788, 640)):
        circle(sx, sy, 30, TEAL)
        circle(sx, sy, 19, NAVY)
        circle(sx, sy, 9, AMBER)
    # The live socket the plug is entering: amber halo, dark well.
    circle(742, 522, 46, AMBER)
    circle(742, 522, 32, CORAL_DARK)
    circle(742, 522, 20, NAVY_DEEP)

    # Console panel under the moon with three indicator lamps.
    polygon([(612, 742), (848, 742), (882, 824), (580, 824)], TEAL_DARK)
    polygon([(632, 758), (830, 758), (854, 810), (610, 810)], TEAL)
    for lx, lamp in ((676, CREAM), (732, AMBER), (788, CORAL)):
        circle(lx, 784, 15, NAVY_DEEP)
        circle(lx, 784, 9, lamp)

    # --- The operator robot, left, in profile facing the moon ---
    # Torso: cream bell shape with a teal collar and hem.
    polygon([(252, 640), (452, 640), (486, 842), (218, 842)], CREAM)
    ellipse(352, 842, 134, 26, CREAM)
    polygon([(252, 640), (452, 640), (462, 692), (242, 692)], TEAL)
    polygon([(228, 800), (476, 800), (486, 842), (218, 842)], CREAM_SHADE)
    # Rotary dial on the chest: teal ring, finger holes, coral hub.
    circle(366, 748, 62, TEAL_DARK)
    circle(366, 748, 52, CREAM)
    for i in range(8):
        ang = math.radians(-90 + i * 40)
        circle(366 + 36 * math.cos(ang), 748 + 36 * math.sin(ang), 8, TEAL)
    circle(366, 748, 17, CORAL)

    # Far arm hanging at its side: shaded sleeve, teal cuff.
    thick_line(258, 684, 214, 788, 52, CREAM_SHADE)
    thick_line(222, 762, 210, 800, 54, TEAL)
    circle(210, 806, 24, CREAM_SHADE)

    # Neck post joining helmet to collar (no floating head).
    rect(318, 596, 402, 668, TEAL_DARK)
    rect(318, 626, 402, 644, TEAL)

    # Head: big cream helmet dome, flat-ish jaw toward the moon.
    circle(356, 452, 176, CREAM)
    polygon([(356, 276), (532, 452), (500, 620), (300, 628), (196, 520),
             (196, 380)], CREAM)
    circle(356, 452, 176, CREAM)
    # Helmet shade crescent on the back of the head.
    crescent(300, 452, 168, 352, 436, 156, CREAM_SHADE)
    # Face plate seam and cheek vent slots.
    arc_band(356, 452, 150, 142, -58, 62, CREAM_SHADE)
    for vy in (486, 516, 546):
        thick_line(224, vy, 268, vy, 13, TEAL_DARK)
    # Amber visor eye: one bold glowing slot, the face's focal point.
    rounded_rect(398, 404, 524, 478, 34, NAVY_DEEP)
    rounded_rect(414, 418, 508, 464, 22, AMBER)
    circle(486, 434, 10, CREAM)

    # Headset: band over the dome, teal ear cup, mic boom to the jaw.
    arc_band(356, 452, 196, 172, 168, 372, TEAL)
    circle(300, 462, 74, TEAL_DARK)
    circle(300, 462, 60, TEAL)
    circle(300, 462, 30, CREAM)
    circle(300, 462, 13, CORAL)
    polyline([(330, 522), (430, 578), (492, 574)], 17, TEAL_DARK)
    rounded_rect(478, 552, 540, 596, 20, CORAL)
    thick_line(500, 562, 500, 586, 7, CORAL_DARK)
    thick_line(516, 562, 516, 586, 7, CORAL_DARK)

    # Near arm reaching to the moon, hand gripping the plug.
    thick_line(440, 700, 588, 606, 62, CREAM)
    thick_line(560, 624, 612, 592, 66, TEAL)
    circle(628, 580, 36, CREAM)
    for fx, fy in ((606, 552), (634, 544), (658, 556)):
        circle(fx, fy, 17, CREAM)
    # The coral plug, prongs entering the live socket.
    polygon([(640, 548), (706, 516), (724, 552), (662, 588)], CORAL)
    thick_line(706, 528, 742, 522, 13, CREAM_SHADE)
    thick_line(652, 556, 676, 544, 8, CORAL_DARK)
    thick_line(664, 572, 688, 560, 8, CORAL_DARK)

    # Cable: from the plug, looping down and back to a socket on the
    # operator's hem, closing the circuit.
    polyline([(648, 584), (612, 690), (520, 786), (420, 830), (344, 838)],
             15, CORAL)
    circle(336, 838, 17, CORAL_DARK)
    circle(336, 838, 9, AMBER)

    # The hour nobody else is awake: straight lettering in the empty
    # navy field below the cable, clear of the console and the ring.
    straight_text("03:00", 540, 870, 36, CREAM, stroke=6.0)

    # --- Patch ring: cream band, coral pinstripes, curved lettering ---
    # Drawn last so it clips the scene into a clean circular patch.
    ring(cx, cy, 496, 404, CREAM)
    ring(cx, cy, 496, 484, CORAL)
    ring(cx, cy, 416, 404, CORAL)
    arc_text("NIGHT SHIFT", cx, cy, 450, -90, 104, 56, NAVY, stroke=10.5)
    arc_text("OPERATOR", cx, cy, 450, 90, 82, 56, NAVY, flip=True,
             stroke=10.5)
    # Side stars in the band, separating the two lines of lettering.
    star4(64, 512, 26, CORAL)
    star4(960, 512, 26, CORAL)


def downsample():
    """Box-downsample the supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * BW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            o = x * 3
            row[o] = r // n
            row[o + 1] = g // n
            row[o + 2] = b // n
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    return len(png)


def main():
    draw_patch()
    size = write_png(OUT, downsample())
    print(f"wrote {OUT} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
