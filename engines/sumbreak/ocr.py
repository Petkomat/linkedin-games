"""Read a Sumbreak board from a screenshot.

LinkedIn draws each tile as a coloured square or, for some guests, as a
coloured circle that grows with its number, on a pale card. An emptied cell is
pale beige or shows nothing. There are no grid lines, so the shared grid
finder (`engines.vision.grid`) has nothing to go on: the tiles themselves
show where the cells are.

1. **Tiles:** the clearly coloured pixels are cut into blobs, the groups of
   them that touch. A blob is a tile if it is about as high as wide and fills
   most of its box: a square nearly all of it, a circle 79%. Text, confetti
   and specks don't. A special tile may fill less, as a +2 tile's diamond
   does, or a starburst; it is known by its "×2", "×4" or "+2".
2. **Board:** tiles whose middles are as high (or as far left) as each
   other's are in one row (column). The step between cells is the most usual
   distance from a tile to the nearest one in its row or column. On a board
   that can be solved, every tile has a neighbour one step away, so the
   board is the biggest group of tiles linked that way. Coloured things
   elsewhere on the page, such as a signed-in member's logo and photo in the
   top bar, are not linked to it, even when they sit above a column. Nor are
   tiles less than 0.3 of a step across, such as those in a note's text
   below the board.
3. **Grid:** the board's rows and columns are evenly spaced, and a row or
   column may be empty: every step between two of them must be a whole
   number of pitches.
4. **Numbers:** a tile's number is printed in a darker shade of its colour.
   Its shades go to the shared glyph reader, unless they hold a sign: a mark
   shorter than the digits, an x or a +. "×2" is a x2 tile, "×4" a x4 tile,
   "+2" a +2 tile.
5. **Refused:** a tile with any other sign, a mark the glyph reader finds
   like no digit, and a coloured shape on a cell that is no tile, raise
   ValueError. A tile not seen would be an empty cell.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..vision import GridGeometry, ImageSource, Lattice, Unreadable, load_rgb, read_number, split_glyphs
from .model import SPECIALS, Puzzle, Tile

COLOURFUL = 40  # a pixel whose channels differ by more than this is part of a tile (tiles ~90-200, the card 5)
MIN_SIDE = 12  # px; anything smaller can't hold a readable number
ROUND = 0.8  # a tile's box is at most this far from square (height / width)
FILLED = 0.65  # share of its box a tile fills: a square ~0.98, a circle 0.79, a letter less
SHAPED = 0.4  # share of its box a x2 or x4 tile of another shape fills at least, such as a starburst (~0.55-0.67)
SHAPE = 0.3  # of the pitch: a coloured shape this big on a cell is either a tile or refused
ALIGNED = 0.25  # of the usual tile's side: how far apart middles in one row or column may be
LINKED = 1.5  # steps between cells: neighbours on the board are 1 apart, the next tiles but one 2
ON_LATTICE = 0.15  # of the pitch: how far a tile's middle may be off its cell's
MIN_CELLS = 3  # rows and columns; LinkedIn's result screen has a 2x2 board as an icon
DARKER = 50  # a number's pixels are darker than their tile by more than this
SPECK = 0.3  # of the tallest mark on a tile: anything shorter is a speck, not a mark
SIGN = 0.8  # of the tallest mark: a shorter one is a sign, not a digit (the x of x2 is 0.58 of its 2)
STROKES = 0.8  # share of an x's two diagonals that are ink
MATCH = 0.58  # a mark that matches its nearest digit less is no digit (digits >= 0.636, a + <= 0.545; see README)
UNKNOWN_SIGN = "an unknown sign"
KNOWN = "x2, x4 and +2"  # the special tiles, for messages


@dataclass(frozen=True)
class Scan:
    """What `scan` saw: the puzzle plus where its grid is in the image."""

    puzzle: Puzzle
    grid: GridGeometry


@dataclass(frozen=True)
class _Tile:
    top: int
    left: int
    bottom: int  # exclusive
    right: int  # exclusive

    @property
    def middle(self) -> tuple[float, float]:
        return (self.left + self.right) / 2, (self.top + self.bottom) / 2

    @property
    def height(self) -> int:
        return self.bottom - self.top

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def side(self) -> int:
        return min(self.height, self.width)

    @property
    def box(self) -> tuple[slice, slice]:
        return slice(self.top, self.bottom), slice(self.left, self.right)

    def within(self, other: _Tile) -> bool:
        return other.top <= self.top and other.left <= self.left and self.bottom <= other.bottom and self.right <= other.right


def read_puzzle(image: ImageSource) -> Puzzle:
    return scan(image).puzzle


def scan(image: ImageSource) -> Scan:
    rgb = load_rgb(image)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]  # 5x faster than max and min along the colour axis
    colourful = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) > COLOURFUL
    blobs = _blobs(colourful)
    is_tile = [_is_tile(blob, rgb, colourful) for blob in blobs]
    tiles = [blob for blob, tile in zip(blobs, is_tile) if tile]
    if not tiles:
        raise ValueError("no tiles in the image")
    tolerance = ALIGNED * float(np.median([tile.side for tile in tiles]))
    tiles = _on_board(tiles, tolerance)
    xs = _lattice([tile.middle[0] for tile in tiles], tolerance)
    ys = _lattice([tile.middle[1] for tile in tiles], tolerance)
    if abs(ys.pitch / xs.pitch - 1) > ON_LATTICE:
        raise ValueError("the tiles are not on a grid of square cells")
    grid = GridGeometry(xs, ys)
    numbers: list[list[Tile | None]] = [[None] * grid.cols for _ in range(grid.rows)]
    for tile in tiles:
        x, y = tile.middle
        row, col = _index(y, ys), _index(x, xs)
        label = _label(rgb[tile.box], colourful[tile.box])
        if label is None or numbers[row][col] is not None:
            raise ValueError(f"no single number on the tile in row {row + 1}, column {col + 1}")
        if isinstance(label, str) and label not in SPECIALS:
            raise ValueError(f"a tile showing {label} in row {row + 1}, column {col + 1}: only numbers, {KNOWN} are known")
        numbers[row][col] = label
    for blob, known in zip(blobs, is_tile):
        cell = _cell(blob.middle, grid)
        if known or cell is None or max(blob.height, blob.width) < SHAPE * grid.pitch:
            continue
        if not any(blob.within(tile) for tile in tiles):  # not a bit of a number's ink
            row, col = cell
            raise ValueError(f"a shape that is no tile in row {row + 1}, column {col + 1}: only squares, circles, {KNOWN} are known")
    return Scan(Puzzle(tuple(tuple(row) for row in numbers)), grid)


def _blobs(mask: np.ndarray) -> list[_Tile]:
    """The boxes of the groups of True pixels that touch (side by side or one
    above the other).

    Each row's runs of True pixels are joined with the runs they overlap in the
    row above, in a union-find, so it takes one pass however big a blob is."""
    padded = np.zeros((mask.shape[0], mask.shape[1] + 2), dtype=np.int8)
    padded[:, 1:-1] = mask
    steps = np.diff(padded, axis=1)
    rows, starts = np.nonzero(steps == 1)
    _, ends = np.nonzero(steps == -1)  # in the same order: row by row, left to right
    parent = list(range(len(rows)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first_in_row = np.searchsorted(rows, np.arange(mask.shape[0] + 1))
    for y in range(1, mask.shape[0]):
        above, here = range(first_in_row[y - 1], first_in_row[y]), range(first_in_row[y], first_in_row[y + 1])
        i, j = above.start, here.start
        while i < above.stop and j < here.stop:
            if starts[i] < ends[j] and starts[j] < ends[i]:
                parent[root(j)] = root(i)
            if ends[i] < ends[j]:
                i += 1
            else:
                j += 1

    boxes: dict[int, list[int]] = {}
    for k in range(len(rows)):
        box = boxes.setdefault(root(k), [rows[k], starts[k], rows[k] + 1, ends[k]])
        box[0], box[1] = min(box[0], rows[k]), min(box[1], starts[k])
        box[2], box[3] = max(box[2], rows[k] + 1), max(box[3], ends[k])
    return [_Tile(int(t), int(l), int(b), int(r)) for t, l, b, r in boxes.values()]


def _is_tile(blob: _Tile, rgb: np.ndarray, colourful: np.ndarray) -> bool:
    """Is `blob` about as high as wide, and does it fill most of its box? A
    special tile may fill less, as a +2 tile's diamond (0.54) or a starburst
    does, and shows it by its "x2", "x4" or "+2"."""
    if blob.side < MIN_SIDE or blob.side < ROUND * max(blob.height, blob.width):
        return False
    filled = colourful[blob.box].mean()
    return filled >= FILLED or (filled >= SHAPED and _label(rgb[blob.box], colourful[blob.box]) in SPECIALS)


def _on_board(tiles: list[_Tile], tolerance: float) -> list[_Tile]:
    """The biggest group of tiles linked by neighbours one step apart in a row
    or a column, the step being the most usual distance between such tiles.

    A tile less than SHAPE of a step across is not on the board: the smallest,
    a 1's circle, is 0.38 of a cell across. Since 2026-12-08 a note below the
    board shows a round 2 and a square 2 in its text, 0.15 of a cell across,
    in line with a column and 1.2 cells below the last row (sumbreak13.png
    and sumbreak14.png)."""

    def apart(a: _Tile, b: _Tile) -> float | None:
        """How far apart in their row or column; None if in neither."""
        (ax, ay), (bx, by) = a.middle, b.middle
        if abs(ay - by) <= tolerance:
            return abs(ax - bx)
        return abs(ay - by) if abs(ax - bx) <= tolerance else None

    nearest = [
        min((d for other in tiles if other is not tile and (d := apart(tile, other)) is not None), default=None)
        for tile in tiles
    ]
    steps = [d for d in nearest if d is not None]
    if not steps:
        return []
    step = float(np.median(steps))
    reach = LINKED * step
    left = {i for i, tile in enumerate(tiles) if max(tile.height, tile.width) >= SHAPE * step}
    groups = []
    while left:
        group, todo = set(), [left.pop()]
        while todo:
            i = todo.pop()
            group.add(i)
            linked = {j for j in left if (d := apart(tiles[i], tiles[j])) is not None and d <= reach}
            left -= linked
            todo += linked
        groups.append(group)
    return [tiles[i] for i in max(groups, key=len, default=())]


def _lattice(middles: list[float], tolerance: float) -> Lattice:
    """The rows (or columns) through `middles`: evenly spaced, some maybe empty."""
    lines: list[list[float]] = []
    for middle in sorted(middles):
        if lines and middle - lines[-1][-1] <= tolerance:
            lines[-1].append(middle)
        else:
            lines.append([middle])
    centres = [sum(line) / len(line) for line in lines]
    if len(centres) < 2:
        raise ValueError("the tiles are not on a grid")
    span = centres[-1] - centres[0]
    pitch = span / round(span / min(b - a for a, b in zip(centres, centres[1:])))  # averaged over the board
    steps = [(c - centres[0]) / pitch for c in centres]
    if any(abs(step - round(step)) > ON_LATTICE for step in steps):
        raise ValueError("the tiles are not evenly spaced")
    cells = round(steps[-1]) + 1
    if cells < MIN_CELLS:
        raise ValueError(f"{cells} rows or columns of tiles is too few for a board")
    return Lattice(centres[0] - pitch / 2, pitch, cells)


def _index(middle: float, lattice: Lattice) -> int:
    return int((middle - lattice.start) // lattice.pitch)


def _cell(middle: tuple[float, float], grid: GridGeometry) -> tuple[int, int] | None:
    """The cell of `grid` whose middle `middle` is on, if any."""
    (x, y), cell = middle, []
    for at, lattice in ((y, grid.ys), (x, grid.xs)):
        steps = (at - lattice.start) / lattice.pitch - 0.5
        index = round(steps)
        if not 0 <= index < lattice.cells or abs(steps - index) > ON_LATTICE:
            return None
        cell.append(index)
    return cell[0], cell[1]


def _label(box: np.ndarray, colourful: np.ndarray) -> Tile | None:
    """What a tile shows, from the pixels of its box: its number, DOUBLE for
    "x2", QUADRUPLE for "x4" and PLUS_TWO for "+2", what else it shows if it
    has a sign ("x", "x16", "+", "+6", "an unknown sign"), or None if it shows
    nothing.

    The tile's own colour is the most common one in it. The ink is the pixels
    darker than halfway to its darkest: the paler edges of small, blurry
    digits would close the gap in a 6, which then reads as 8. The ink may be
    grey: "x2" is printed in a greyish purple. The marks are cut and their
    holes counted on that ink, but the glyph reader compares their shapes on
    the shades from the tile's colour to the darkest, which show where a thin
    stroke lies to a fraction of a pixel: cut at halfway, a thin 3 on a
    circle matched a 3 only 0.572, too little to be read.

    The digits of a number are all as tall. A shorter mark is a sign, and so
    is an x or a + of any height: the result screen's icon shows a tile with
    only an x on it, and the + of "+2" is 0.86 as tall as its 2. An x before
    the digits stands for "times", a + for "plus"; any other sign is not
    known, and neither is a mark as tall as the digits that the glyph reader
    finds like no digit. A speck is no mark."""
    brightness = box.mean(axis=2)
    colour = np.median(brightness[colourful])
    darkest = brightness.min()
    if darkest > colour - DARKER:
        return None
    shade = np.clip((colour - brightness) / (colour - darkest), 0, 1)  # 1 at the darkest
    ink = shade > 0.5
    marks = split_glyphs(ink, speck=SPECK)
    tallest = max(mark.shape[0] for _, mark in marks)
    signs = [i for i, (_, mark) in enumerate(marks) if mark.shape[0] < SIGN * tallest or _operator(mark)]
    if signs and (signs != [0] or not _operator(marks[0][1])):
        return UNKNOWN_SIGN
    digits = shade.copy()  # the reader cuts at 0.5 too, but compares shapes on the shades
    if signs:  # an x or a +: the digits after it are the factor or what is added
        left, sign = marks[0]
        digits[:, : left + sign.shape[1]] = 0
    try:
        number = read_number(digits, at_least=MATCH)
    except Unreadable:  # a mark as tall as the digits that is no digit
        return UNKNOWN_SIGN
    if not signs:
        return number
    return _operator(marks[0][1]) + ("" if number is None else str(number))  # "x2" is DOUBLE, "+2" PLUS_TWO


def _operator(mark: np.ndarray) -> str:
    """ "x" if `mark` is an x, "+" if it is a +, else ""."""
    return "x" if _is_times(mark) else "+" if _is_plus(mark) else ""


def _is_plus(mark: np.ndarray) -> bool:
    """Is `mark` a +: a stroke down the middle and one across it, and its
    corners empty? The + of "+2" is as tall as 0.86 of its 2 (sumbreak11.png),
    so it is told from the digits by its shape, not its height."""
    height, width = mark.shape
    if not ROUND <= width / height <= 1 / ROUND:
        return False
    down = mark[:, 2 * width // 5 : 3 * width // 5 + 1].any(axis=1).mean()
    across = mark[2 * height // 5 : 3 * height // 5 + 1].any(axis=0).mean()
    corners = [mark[rows, cols] for rows in (slice(None, height // 3), slice(-(height // 3), None))
               for cols in (slice(None, width // 3), slice(-(width // 3), None))]  # fmt: skip
    return down >= STROKES and across >= STROKES and not any(corner.any() for corner in corners)


def _is_times(mark: np.ndarray) -> bool:
    """Is `mark` an x: two strokes from corner to corner, with nothing at the
    middles of its sides (as a + would have)? A stroke may be a pixel off the
    diagonal: a small x's ends are blurred away (9 px across on sumbreak6.png)."""
    height, width = mark.shape
    if not ROUND <= width / height <= 1 / ROUND:
        return False
    near = mark.copy()
    near[:, 1:] |= mark[:, :-1]
    near[:, :-1] |= mark[:, 1:]
    rows = np.arange(height)
    cols = np.round(rows * (width - 1) / max(1, height - 1)).astype(int)
    on_strokes = np.concatenate([near[rows, cols], near[rows, width - 1 - cols]]).mean()
    band_h, band_w = max(1, height // 5), max(1, width // 5)
    across = slice(2 * height // 5, 3 * height // 5 + 1), slice(2 * width // 5, 3 * width // 5 + 1)
    sides = mark[:band_h, across[1]], mark[-band_h:, across[1]], mark[across[0], :band_w], mark[across[0], -band_w:]
    return on_strokes >= STROKES and not any(side.any() for side in sides)
