"""Domain model for LinkedIn Sumbreak.

A grid of tiles, most of them numbered. Dragging a tile onto an orthogonal
neighbour with the same number merges them: the neighbour now shows their sum,
and the dragged tile's cell stays empty for the rest of the game. A x2 tile
(DOUBLE) merges with any number next to it, either way round, and the cell it
is dropped on shows that number doubled; a x4 tile (QUADRUPLE) multiplies it
by 4 the same way, and a +2 tile (PLUS_TWO) adds 2 to it. Tiles never move,
so a merge never reaches across an empty cell or along a diagonal. Merge until
one tile remains.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..common import Cell

__all__ = ["ADDENDS", "DOUBLE", "FACTORS", "PLUS_TWO", "QUADRUPLE", "SPECIALS", "Cell", "Merge", "Puzzle", "Tile", "merged"]

DOUBLE = "x2"  # the tile that doubles the number it merges with
QUADRUPLE = "x4"  # the tile that multiplies the number it merges with by 4
PLUS_TWO = "+2"  # the tile that adds 2 to the number it merges with
FACTORS = {DOUBLE: 2, QUADRUPLE: 4}  # the tiles that multiply, and by what
ADDENDS = {PLUS_TWO: 2}  # the tiles that add, and how much
SPECIALS = frozenset(FACTORS) | frozenset(ADDENDS)  # the tiles that merge with any number
Tile = int | str  # a number, or one of SPECIALS


@dataclass(frozen=True)
class Puzzle:
    numbers: tuple[tuple[Tile | None, ...], ...]  # row by row; None is an empty cell

    @property
    def rows(self) -> int:
        return len(self.numbers)

    @property
    def cols(self) -> int:
        return len(self.numbers[0]) if self.numbers else 0

    def tiles(self) -> dict[Cell, Tile]:
        """Every tile, by cell."""
        return {
            (r, c): number
            for r, row in enumerate(self.numbers)
            for c, number in enumerate(row)
            if number is not None
        }


@dataclass(frozen=True)
class Merge:
    """Drag the tile on `source` onto its neighbour `target`, which keeps the result."""

    source: Cell
    target: Cell


def merged(dragged: Tile, onto: Tile) -> int:
    """What a merge leaves on the cell it is dropped on: two equal numbers add
    up, a x2 (x4) tile multiplies the number it meets by 2 (4), and a +2 tile
    adds 2 to it, whichever of them is dragged."""
    special, number = (dragged, onto) if dragged in SPECIALS else (onto, dragged)
    if special in FACTORS:
        return FACTORS[special] * number
    if special in ADDENDS:
        return ADDENDS[special] + number
    return dragged + onto
