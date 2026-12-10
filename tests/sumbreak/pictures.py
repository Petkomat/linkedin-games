"""Sumbreak boards drawn the way LinkedIn draws them, for boards bigger than
the one real screenshot.

Tiles are squares, or circles that grow with their number, in LinkedIn's
colours (read from its page's SVG), on its pale card. The numbers are in
Pillow's own font, so this checks finding the board and its cells more than
reading digits, which the real screenshots check.

A x2 tile is purple with "×2" in a greyish purple, as on sumbreak5.png: a
square with a pale diamond, or, in the look with circles, a starburst. The
real one is a scalloped circle (sumbreak6.png) or, on 2026-12-08, a
12-pointed starburst filling 63% of its box (sumbreak13.png); a starburst
with deeper points checks that a spikier x2 tile is still read. A x4 tile is the same
with "×4", in the same colours as on sumbreak10.png. Pillow's font has no ×,
so it is drawn as two strokes. A +2 tile is a purple diamond with "+2" on it,
as on sumbreak11.png (circles), its + drawn as two strokes 0.86 as tall as
the 2; how it looks among squares is not known, so it is drawn the same.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFont

from engines.sumbreak import ADDENDS, FACTORS, SPECIALS, Puzzle

PAGE = (244, 242, 238)
CARD = (248, 250, 253)
EMPTY = (233, 226, 220)  # an emptied square
# (tile, number) colours for 1, 2, 4, ... in turn; 1, 2, 4, 16, 32 and 64 are LinkedIn's
COLOURS = [
    ((152, 164, 255), (44, 54, 137)),
    ((103, 195, 255), (0, 77, 127)),
    ((54, 219, 255), (0, 93, 113)),
    ((240, 160, 255), (110, 40, 130)),
    ((163, 241, 154), (20, 110, 20)),
    ((218, 228, 113), (95, 102, 0)),
    ((245, 212, 95), (110, 92, 0)),
    ((255, 177, 97), (130, 70, 0)),
]
FACTOR_TILE, DIAMOND, FACTOR_INK = (214, 149, 255), (230, 191, 255), (87, 55, 94)  # read from sumbreak5.png
STAR_POINTS = 12
BOARD = 384  # px across at scale 1, as on LinkedIn's 3x3 board
MARGIN = 200


def drawn(puzzle: Puzzle, circles: bool = False, scale: int = 1, star: float | None = None) -> Image.Image:
    """`puzzle` drawn on a page, at `scale` pixels per page pixel. A starburst's
    points go in to `star` of its radius (0.85 if None)."""
    star = 0.85 if star is None else star
    pitch = scale * BOARD / puzzle.cols
    side = 0.9 * pitch
    largest = max(n for row in puzzle.numbers for n in row if n is not None and n not in SPECIALS)
    width = round(2 * MARGIN * scale + BOARD * scale)
    page = Image.new("RGB", (width, width), PAGE)
    draw = ImageDraw.Draw(page)
    draw.rectangle((MARGIN * scale / 2, MARGIN * scale / 2, width - MARGIN * scale / 2, width - MARGIN * scale / 2), fill=CARD)
    font = ImageFont.load_default(size=max(10, round(0.18 * pitch)))
    for r, row in enumerate(puzzle.numbers):
        for c, number in enumerate(row):
            x, y = MARGIN * scale + (c + 0.5) * pitch, MARGIN * scale + (r + 0.5) * pitch
            if number is None:
                if not circles:
                    draw.rounded_rectangle(_box(x, y, side), radius=side / 15, fill=EMPTY)
                continue
            if number in FACTORS:
                if circles:
                    draw.polygon(_star(x, y, 0.35 * pitch, star), fill=FACTOR_TILE)
                else:
                    draw.rounded_rectangle(_box(x, y, side), radius=side / 15, fill=FACTOR_TILE)
                    draw.regular_polygon((x, y, 0.38 * side), 4, rotation=45, fill=DIAMOND)
                _times(draw, x, y, font, FACTORS[number])
                continue
            if number in ADDENDS:  # corner to corner 0.53 of a cell, as on sumbreak11.png
                draw.regular_polygon((x, y, 0.265 * pitch), 4, rotation=45, fill=FACTOR_TILE)
                _plus(draw, x, y, font, ADDENDS[number])
                continue
            fill, ink = COLOURS[(number.bit_length() - 1) % len(COLOURS)]
            if circles:  # from 0.4 of a cell across for 1 to 0.85 for the biggest number
                grown = (number.bit_length() - 1) / max(1, largest.bit_length() - 1)
                draw.ellipse(_box(x, y, pitch * (0.4 + 0.45 * grown)), fill=fill)
            else:
                draw.rounded_rectangle(_box(x, y, side), radius=side / 15, fill=fill)
            draw.text((x, y), str(number), fill=ink, font=font, anchor="mm")
    return page


def _box(x: float, y: float, side: float) -> tuple[float, float, float, float]:
    return x - side / 2, y - side / 2, x + side / 2, y + side / 2


def _star(x: float, y: float, radius: float, inner: float) -> list[tuple[float, float]]:
    """The corners of a starburst around (x, y), its points going in to `inner` of `radius`."""
    corners = []
    for k in range(2 * STAR_POINTS):
        reach = radius if k % 2 == 0 else inner * radius
        angle = math.pi * k / STAR_POINTS - math.pi / 2
        corners.append((x + reach * math.cos(angle), y + reach * math.sin(angle)))
    return corners


def _times(draw: ImageDraw.ImageDraw, x: float, y: float, font, factor: int) -> None:
    """ "×2" or "×4" around (x, y), the × 0.6 as tall as the digit, as LinkedIn prints it."""
    digit = str(factor)
    left, top, right, bottom = draw.textbbox((0, 0), digit, font=font, anchor="lt")
    width, height = right - left, bottom - top
    times = 0.6 * height
    start = x - (times + 0.5 * times + width) / 2
    at = start + 1.5 * times
    draw.text((at, y), digit, fill=FACTOR_INK, font=font, anchor="lm")
    _, top, _, bottom = draw.textbbox((at, y), digit, font=font, anchor="lm")
    middle, stroke = (top + bottom) / 2, max(1, round(height / 8))
    for sign in (-1, 1):
        draw.line((start, middle - sign * times / 2, start + times, middle + sign * times / 2), fill=FACTOR_INK, width=stroke)


def _plus(draw: ImageDraw.ImageDraw, x: float, y: float, font, addend: int) -> None:
    """ "+2" around (x, y), the + 0.86 as tall as the digit, as LinkedIn prints it."""
    digit = str(addend)
    left, top, right, bottom = draw.textbbox((0, 0), digit, font=font, anchor="lt")
    width, height = right - left, bottom - top
    plus = 0.86 * height
    start = x - (plus + 0.3 * plus + width) / 2
    at = start + 1.3 * plus
    draw.text((at, y), digit, fill=FACTOR_INK, font=font, anchor="lm")
    _, top, _, bottom = draw.textbbox((at, y), digit, font=font, anchor="lm")
    middle, stroke = (top + bottom) / 2, max(1, round(height / 8))
    draw.line((start, middle, start + plus, middle), fill=FACTOR_INK, width=stroke)
    draw.line((start + plus / 2, middle - plus / 2, start + plus / 2, middle + plus / 2), fill=FACTOR_INK, width=stroke)
