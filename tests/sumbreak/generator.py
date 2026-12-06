"""Random solvable Sumbreak boards, for stress tests.

A board is built backwards from its last tile: one tile on a random cell of
an empty grid is broken in two again and again, the new part going to an
empty neighbour, until every cell holds a tile. A break makes two halves, or,
for a board with x2 tiles, a half and a x2 tile, or, for a board with x4
tiles, a quarter and a x4 tile, or, for a board with +2 tiles, the number less
2 and a +2 tile, either of them on the new cell. Only an even number has
halves, and only a number over 2 leaves something when 2 is taken away, so
+2 tiles make numbers that are no power of 2, as on sumbreak11 (3 and 6).
Played forwards, the breaks are merges, so every board this makes can be
solved, though often in other ways too. A board that runs out of tiles to
break before it is full (they are all 1s or special tiles, or have no empty
neighbour) is thrown away and built again, starting from a bigger number after
a few tries.
"""

from __future__ import annotations

import random

from engines.sumbreak import DOUBLE, PLUS_TWO, QUADRUPLE, SPECIALS, Puzzle

TRIES = 20  # boards to throw away before starting from a bigger number


def random_puzzle(
    rows: int, cols: int, seed: int, spread: int = 0, doubles: int = 0, quadruples: int = 0, pluses: int = 0
) -> Puzzle:
    """A full board with `doubles` x2 tiles, `quadruples` x4 tiles and
    `pluses` +2 tiles. The last tile is the smallest power of 2 that could
    fill it, doubled `spread` times: the bigger, the more different the
    numbers. sumbreak1 is 128 on 3x3, a spread of 3."""
    rng = random.Random(seed)
    power = (rows * cols - 1 - doubles).bit_length() + spread
    while True:
        for _ in range(TRIES):
            tiles = _broken(rows, cols, 1 << power, doubles, quadruples, pluses, rng)
            if tiles is not None:
                return Puzzle(tuple(tuple(tiles[r, c] for c in range(cols)) for r in range(rows)))
        power += 1


def _broken(
    rows: int, cols: int, total: int, doubles: int, quadruples: int, pluses: int, rng: random.Random
) -> dict[tuple[int, int], int | str] | None:
    tiles: dict[tuple[int, int], int | str] = {(rng.randrange(rows), rng.randrange(cols)): total}
    doubling = set(rng.sample(range(rows * cols - 1), doubles))  # which breaks leave a x2 tile
    others = sorted(set(range(rows * cols - 1)) - doubling)
    quadrupling = set(rng.sample(others, quadruples)) if quadruples else set()  # and which a x4 tile
    others = sorted(set(others) - quadrupling)
    adding = set(rng.sample(others, pluses)) if pluses else set()  # and which a +2 tile
    while len(tiles) < rows * cols:
        step = len(tiles) - 1
        special = PLUS_TWO if step in adding else QUADRUPLE if step in quadrupling else DOUBLE if step in doubling else None
        breaks = [
            (cell, free)
            for cell, number in tiles.items()
            if number not in SPECIALS and _breaks(number, special)
            for free in _neighbours(cell, rows, cols)
            if free not in tiles
        ]
        if not breaks:
            return None
        cell, free = rng.choice(breaks)
        tiles[cell] = tiles[free] = _broken_into(tiles[cell], special)
        if special is not None:
            tiles[rng.choice((cell, free))] = special
    return tiles


def _breaks(number: int, special: str | None) -> bool:
    """Can `number` be broken into a part and `special` (None: two halves)?"""
    if special == PLUS_TWO:
        return number > 2
    return number % (4 if special == QUADRUPLE else 2) == 0


def _broken_into(number: int, special: str | None) -> int:
    """The part `number` leaves beside `special`, or each half if None."""
    if special == PLUS_TWO:
        return number - 2
    return number // (4 if special == QUADRUPLE else 2)


def _neighbours(cell: tuple[int, int], rows: int, cols: int) -> list[tuple[int, int]]:
    r, c = cell
    return [(r + dr, c + dc) for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= r + dr < rows and 0 <= c + dc < cols]
