"""Read printed characters: numbers on badges, capital letters on tiles.

Each glyph's HOG descriptor (a histogram of gradient directions per zone) is
compared with templates of the characters it could be. The templates are
rendered from Pillow's bundled font at several stroke weights, so they don't
depend on any fonts being installed. Gradient directions are less sensitive to
stroke weight and font than raw pixels are. A 1 is also compared with
Pillow's 1 with a slab foot added, as LinkedIn prints it on round tiles.

Before comparing, the candidates are narrowed to characters with the glyph's
number of holes (8 and B have two; 0, 6, 9, A, D, O, P, Q, R and sometimes 4
have one), which holds in any plain font. That alone separates most of the
usual mix-ups (3/8, 9/8, 5/6, O/C).

Four pairs of letters are each one letter plus a part the other hasn't got,
and Chrome on Linux (the daily check) draws them bolder and wider than
Pillow, so their HOG matches lie close together or the wrong way round. A
glyph read as either letter of a pair is decided by looking for the part:
- J or I: a J's foot reaches left of its stem, an I is a straight bar.
  LinkedIn's J on Linux drops below the line and turns left in a short foot;
  its HOG matched Pillow's I 0.94 and Pillow's J, which curls round on the
  line, 0.12.
- N or M: across the middle third of its width an N's ink sinks along the
  diagonal; an M's V goes down and up again. On Linux an M's V stops short of
  the line, and enlarged 1.5 times the M matched Pillow's N 0.72, its own
  letter only 0.62.
- G or C, Q or O: a G's bar and a Q's tail put more ink in the bottom-right
  quarter than in the bottom-left. A C has only its lower end there, and an
  O is as heavy on both sides. Linux's C and O matched Pillow's G and Q
  within 0.06, and a stray pixel beside an O's box tipped it to Q.
The measures go by where most of the ink is (its 5th to 95th percentile, or
the middle of the hole), not by the glyph's box, which a single pixel of
anti-aliasing widens. Each decides only where it is clear: in some fonts and
sizes the two letters measure alike (a G's bar lying on the middle, a small
M's V looking lopsided), and there the HOG's choice stands. The bounds and
what real fonts measure are in engines/wend/README.md.

By default a glyph is read as its nearest digit, however poor the match. A
caller may ask for a match of at least so much (the cosine of the two
descriptors, 1 for the same shape): a glyph that matches even its nearest
digit less is refused with Unreadable, since a sign or an icon is not a
digit. Sumbreak asks for one. The other games don't: a thin LinkedIn 3 on
Zip matched only 0.572, too close to a + (up to 0.52) for one threshold to
serve every game (engines/sumbreak/README.md has the measurements). A symbol
that looks like a digit, such as | or ] for a 1, reads as that digit anyway.
"""

from __future__ import annotations

from functools import cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .morphology import bbox, count_holes, fill_holes

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
HOLES = {
    "0": {1}, "1": {0}, "2": {0}, "3": {0}, "4": {0, 1},
    "5": {0}, "6": {1}, "7": {0}, "8": {2}, "9": {1},
    **{letter: {0} for letter in LETTERS},
    "A": {1}, "B": {2}, "D": {1}, "O": {1}, "P": {1}, "Q": {1}, "R": {1},
}  # fmt: skip
SIDE, ZONES, BINS = 32, 4, 8  # descriptor: SIDExSIDE glyph, ZONESxZONES zones, BINS directions
STROKE_WEIGHTS = (0, 2, 4, 6)
FOOT = 0.2  # of the glyph's height: the bottom rows, where a J's foot turns left
TURN = 0.4  # of its stem's width: how far left of the stem a J's foot reaches at least
SPREAD = 5  # percent of the ink at each end of an axis: beyond where a glyph starts and ends
# Where the look-alike pairs' shape measures are clear: at or below the first
# number the plain letter, at or above the second the one with the part. In
# between, the HOG's choice stands. The ranges are of real fonts' letters.
SINKS = (0.2, 0.4)  # of the height, across the middle third: M 0.34 at most, N 0.24 and more
BAR = (0.85, 1.15)  # bottom right over bottom left: C 1.00 at most, G 0.97 and more
TAIL = (1.1, 1.2)  # the same about the hole's middle: O 1.10 at most, Q 1.20 and more


class Unreadable(ValueError):
    """A glyph that matches no digit well enough to be read as one."""

    def __init__(self, nearest: str, match: float):
        super().__init__(f"a glyph like no digit: the nearest, {nearest}, matches only {match:.2f}")


def read_number(ink: np.ndarray, at_least: float = 0.0) -> int | None:
    """`ink` is a 0..1 map of digit pixels; returns the number or None if
    blank. Raises Unreadable if a glyph in it matches its nearest digit less
    than `at_least` (by default never)."""
    glyphs = split_glyphs(ink)
    if not glyphs:
        return None
    return int("".join(_classify(glyph, DIGITS, at_least) for _, glyph in glyphs))


def read_letter(ink: np.ndarray) -> str | None:
    """`ink` is a 0..1 map of one capital letter's pixels; returns it or None if blank."""
    solid = ink > 0.5
    if not solid.any():
        return None
    return _classify(ink[bbox(solid)], LETTERS)


def split_glyphs(ink: np.ndarray, speck: float = 0.6) -> list[tuple[int, np.ndarray]]:
    """Cut `ink` (a 0..1 or boolean map) into glyphs at empty columns, left to
    right: each glyph's first column, and its pixels cut to their box. A
    glyph shorter than `speck` of the tallest is a speck and dropped; digits
    are all about as tall."""
    columns = np.flatnonzero((ink > 0.5).any(axis=0))
    if columns.size == 0:
        return []
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    glyphs = [(int(run[0]), ink[:, run[0] : run[-1] + 1]) for run in runs]
    glyphs = [(left, glyph[bbox(glyph > 0.5)]) for left, glyph in glyphs]
    tallest = max(glyph.shape[0] for _, glyph in glyphs)
    return [(left, glyph) for left, glyph in glyphs if glyph.shape[0] >= speck * tallest]


def _classify(glyph: np.ndarray, alphabet: str, at_least: float = 0.0) -> str:
    holes = count_holes(glyph > 0.5, min_area=max(2, round(0.02 * glyph.size)))
    allowed = [ch for ch in alphabet if holes in HOLES[ch]] or list(alphabet)
    descriptor = _hog(glyph)
    match, best = max(
        (float(descriptor @ template), ch) for ch, template in _templates(alphabet) if ch in allowed
    )
    if match < at_least:
        raise Unreadable(best, match)
    return _told_apart(best, glyph, allowed)


def _told_apart(best: str, glyph: np.ndarray, allowed: list[str]) -> str:
    """Letters the HOG mixes up, decided by shape instead: if the nearest is
    one of a pair, the pair's test looks for the part the first letter has
    and the second hasn't. If the shape can't tell, the HOG's choice stands."""
    for first, second, has_the_part in (
        ("J", "I", _turns_left_at_its_foot),
        ("N", "M", _has_a_diagonal),
        ("G", "C", _has_a_bar),
        ("Q", "O", _has_a_tail),
    ):
        if best in (first, second) and first in allowed and second in allowed:
            found = has_the_part(glyph)
            return best if found is None else first if found else second
    return best


def _has_a_diagonal(glyph: np.ndarray) -> bool | None:
    """Whether, across the middle third of the glyph's width, its ink sinks
    as along an N's diagonal (by SINKS of its height); an M's V goes down and
    up again there. Each column counts by how deep its ink lies on average,
    not by how much ink it has, so a black N sinks as far as a thin one: its
    diagonal shows in the slits beside it. In a small M the middle third is
    a few columns, its V looks lopsided there, and the shape can't tell."""
    down, right = np.nonzero(glyph > 0.5)
    left_end, right_end = _spread(right)
    top, bottom = _spread(down)
    third = (right_end - left_end) / 3
    columns = [x for x in np.unique(right) if left_end + third < x < right_end - third]
    if len(columns) < 2 or bottom == top:
        return None
    depths = [down[right == x].mean() for x in columns]
    sinks = np.polyfit(columns, depths, 1)[0] * third
    return _clear(float(sinks / (bottom - top)), SINKS)


def _has_a_bar(glyph: np.ndarray) -> bool | None:
    """Whether the glyph's bottom right holds more ink than its bottom left
    (by BAR), as a G's bar makes it; a C has only its lower end there. The
    quarters meet in the middle of the ink's spread, not of its box, so a
    stray pixel beside the box doesn't move them. A G's bar lies about on
    that middle, so in some fonts and sizes it barely counts as bottom ink,
    and the shape can't tell."""
    down, right = np.nonzero(glyph > 0.5)
    middle = float(np.mean(_spread(down))), float(np.mean(_spread(right)))
    return _clear(_bottom_right_over_left(glyph, middle), BAR)


def _has_a_tail(glyph: np.ndarray) -> bool | None:
    """Whether the glyph's bottom right holds more ink than its bottom left
    (by TAIL), as a Q's tail makes it; an O's bottom is as heavy on both
    sides. The quarters meet in the middle of the hole: a tail doesn't move
    it, nor does a stray pixel beside the box, nor a round side whose
    outermost column is a few pixels of arc."""
    solid = glyph > 0.5
    down, right = np.nonzero(fill_holes(solid) & ~solid)
    if down.size == 0:
        return None
    return _clear(_bottom_right_over_left(glyph, (float(down.mean()), float(right.mean()))), TAIL)


def _clear(measure: float, bounds: tuple[float, float]) -> bool | None:
    """True at or above the bounds, False at or below them, None between."""
    low, high = bounds
    return True if measure >= high else False if measure <= low else None


def _bottom_right_over_left(glyph: np.ndarray, middle: tuple[float, float]) -> float:
    """Ink in the glyph's bottom-right quarter over its bottom-left one, the
    quarters meeting at `middle` (row, column). Each pixel is a square, its
    area shared between the quarters where the lines through `middle` cut it,
    so a middle moved by a fraction of a pixel moves the ratio as little."""
    down, right = np.nonzero(glyph > 0.5)
    row, column = middle
    below = np.clip(down + 0.5 - row, 0, 1)
    rightward = np.clip(right + 0.5 - column, 0, 1)
    return float((below * rightward).sum() / max(1e-9, (below * (1 - rightward)).sum()))


def _spread(coordinates: np.ndarray) -> tuple[float, float]:
    """Where the ink starts and ends along one axis, leaving out the SPREAD
    percent at each end: a pixel or two of anti-aliasing beside the box."""
    low, high = np.percentile(coordinates, (SPREAD, 100 - SPREAD))
    return float(low), float(high)


def _turns_left_at_its_foot(glyph: np.ndarray) -> bool:
    """True if the glyph's foot reaches left of its stem, as a J's does, and
    False for a straight bar, an I. The stem is where the top half's rows
    start, and as wide as they are."""
    solid = glyph > 0.5
    height = solid.shape[0]
    top = solid[: max(1, height // 2)]
    top = top[top.any(axis=1)]
    foot = solid[height - max(1, round(FOOT * height)) :]
    foot = foot[foot.any(axis=1)]
    if not top.size or not foot.size:
        return False
    stem_left = np.median(top.argmax(axis=1))
    stem_width = np.median(top.sum(axis=1))
    return stem_left - foot.argmax(axis=1).min() >= TURN * stem_width


@cache
def _templates(alphabet: str) -> tuple[tuple[str, np.ndarray], ...]:
    size = 64
    font = ImageFont.load_default(size=size)
    out = []
    for ch in alphabet:
        for weight in STROKE_WEIGHTS:
            canvas = Image.new("L", (3 * size, 3 * size), 0)
            ImageDraw.Draw(canvas).text(
                (size // 2, size // 4), ch, fill=255, font=font,
                stroke_width=weight, stroke_fill=255,
            )
            ink = np.asarray(canvas, dtype=float) / 255
            ink = ink[bbox(ink > 0.5)]
            out.append((ch, _hog(ink)))
            if ch == "1":
                out.append((ch, _hog(_with_foot(ink))))
    return tuple(out)


def _with_foot(one: np.ndarray) -> np.ndarray:
    """Pillow's 1 with a slab foot, as LinkedIn prints it on round tiles: a
    bar as thick as the stem across its bottom, reaching as far on each side
    of the stem as the flag does to its left."""
    solid = one > 0.5
    stem = np.flatnonzero(solid[-1])
    left, right = int(stem[0]), int(stem[-1]) + 1  # the flag starts at column 0
    height, width = one.shape
    footed = np.zeros((height, max(width, right + left)))
    footed[:, :width] = one
    footed[height - (right - left) :, : right + left] = 1.0
    return footed


def _hog(glyph: np.ndarray) -> np.ndarray:
    """Unit-length histogram of gradient directions over ZONES x ZONES zones."""
    h, w = glyph.shape
    side = max(h, w)  # pad to a square so the aspect ratio is kept ("1" is narrow)
    square = np.zeros((side, side))
    square[(side - h) // 2 : (side - h) // 2 + h, (side - w) // 2 : (side - w) // 2 + w] = glyph
    image = Image.fromarray((square * 255).astype(np.uint8)).resize((SIDE, SIDE), Image.BOX)
    pixels = np.asarray(image.filter(ImageFilter.GaussianBlur(1)), dtype=float) / 255

    gy, gx = np.gradient(pixels)
    magnitude = np.hypot(gx, gy)
    direction = (np.arctan2(gy, gx) % (2 * np.pi)) / (2 * np.pi) * BINS
    lower = np.floor(direction).astype(int) % BINS
    upper_share = direction - np.floor(direction)

    zone = SIDE // ZONES
    features = np.zeros((ZONES, ZONES, BINS))
    for i in range(ZONES):
        for j in range(ZONES):
            cut = (slice(i * zone, (i + 1) * zone), slice(j * zone, (j + 1) * zone))
            m, b, s = magnitude[cut].ravel(), lower[cut].ravel(), upper_share[cut].ravel()
            np.add.at(features[i, j], b, m * (1 - s))
            np.add.at(features[i, j], (b + 1) % BINS, m * s)
    vector = features.ravel()
    return vector / (np.linalg.norm(vector) + 1e-9)
