"""Backtracking Sumbreak solver.

A special tile is a x2, x4 or +2 tile: it merges with any number next to it
and multiplies it by 2 or 4, or adds 2 to it. Numbers only grow, so a tile
with the smallest number on the board can only ever merge with another tile
of that number or with a special tile, and that tile has to be its neighbour
already (a special tile that took another number first shows more than the
smallest). Every smallest tile must merge (or nothing could be left but
itself), so the smallest tiles are paired off first. Each one is a unit whose
options are its merges: with a neighbour with the same number or a special
tile, either of them dragged onto the other.

A merge is not an option if it leaves a board that can no longer end in one
tile, which shows in one of four ways:
  * the tiles fall apart into groups with empty cells between them, which can
    never meet again;
  * a number has no neighbour with its number or a smaller one, which could
    grow to it, nor a special tile: its neighbours only grow or leave, so it
    is stuck;
  * the smallest tiles can't each get a partner of their own;
  * on a board without +2 tiles, the tiles up to some number, in a group that
    touches, can't add up to tiles of twice that number, even with what the
    group's factor tiles add.

The search branches on the unit with the fewest options: one with none is a
dead end, and one with a single option is forced. Boards it has already seen
fail are not searched again. The search stops at the first solution. Every
merge it makes, and every merge it takes back, is written to `trace`.

Two special tiles are never merged: no board has shown what that would do.
"""

from __future__ import annotations

from ..common.trace import Trace
from .model import ADDENDS, FACTORS, SPECIALS, Cell, Merge, Puzzle, Tile, merged

Tiles = dict[Cell, Tile]


def solve(puzzle: Puzzle, trace: Trace | None = None) -> list[Merge] | None:
    trace = Trace() if trace is None else trace
    failed: set[frozenset[tuple[Cell, Tile]]] = set()

    def search(tiles: Tiles) -> list[Merge] | None:
        if len(tiles) <= 1:
            return []
        key = frozenset(tiles.items())
        if key in failed:
            return None
        mark = trace.mark()
        for merge, after in _options(tiles):
            trace.put(merge)
            found = search(after)
            if found is not None:
                return [merge, *found]
            trace.back_to(mark)
        failed.add(key)
        return None

    tiles = puzzle.tiles()
    numbers = _numbers(tiles)
    if len(tiles) > 1 and (
        not numbers
        or (_doubling(tiles) and not all(_doubles_to(min(numbers), number) for number in numbers))
        or _split(tiles)
        or _unpaired(tiles)
        or _uneven(tiles)
        or any(_stuck(cell, tiles) for cell in tiles)
    ):
        return None
    return search(tiles)


def _numbers(tiles: Tiles) -> list[int]:
    return [number for number in tiles.values() if number not in SPECIALS]


def _doubling(tiles: Tiles) -> bool:
    """Has the board no +2 tile? Then merging and multiplying by 2 or 4 keep
    each number's odd part, so a board that can end in one tile has only the
    smallest number doubled, and stays that way."""
    return not any(tile in ADDENDS for tile in tiles.values())


def _options(tiles: Tiles) -> list[tuple[Merge, Tiles]]:
    """The merges of the smallest tile with the fewest that don't lead to a
    dead board, each with the board it leaves."""
    smallest = min(_numbers(tiles))
    best: list[tuple[Merge, Tiles]] | None = None
    for cell, number in tiles.items():
        if number != smallest:
            continue
        options = []
        for other in _neighbours(cell):
            if tiles.get(other) == number or tiles.get(other) in SPECIALS:
                for merge in (Merge(cell, other), Merge(other, cell)):
                    after = _after(tiles, merge)
                    if not _dead(after, merge):
                        options.append((merge, after))
        if best is None or len(options) < len(best):
            best = options
            if len(best) <= 1:
                break  # a dead end, or a forced merge
    # Holes at the edge of the board first: one in the middle is more likely
    # to cut the tiles apart later.
    return sorted(best or [], key=lambda option: _touching(option[0].source, option[1]))


def _touching(cell: Cell, tiles: Tiles) -> int:
    return sum(other in tiles for other in _neighbours(cell))


def _after(tiles: Tiles, merge: Merge) -> Tiles:
    after = dict(tiles)
    after[merge.target] = merged(after.pop(merge.source), after[merge.target])
    return after


def _dead(tiles: Tiles, merge: Merge) -> bool:
    """Can `tiles`, just after `merge`, no longer end in one tile? Only the
    merged tile and the neighbours of the cell it left can have got stuck."""
    if len(tiles) == 1:
        return False
    beside_hole = [cell for cell in _neighbours(merge.source) if cell in tiles]
    if any(_stuck(cell, tiles) for cell in (merge.target, *beside_hole)):
        return True
    # A hole next to one tile can't cut the others apart.
    return (len(beside_hole) > 1 and _split(tiles)) or _unpaired(tiles) or _uneven(tiles)


def _stuck(cell: Cell, tiles: Tiles) -> bool:
    """Has the number on `cell` no neighbour with its number or a smaller one,
    nor a special tile? A smaller number could grow to it: on a board of the
    smallest number doubled, every smaller number doubles up to it. A special
    tile merges with any number, so it is never stuck; one cut off from the
    rest is `_split`."""
    number = tiles[cell]
    if number in SPECIALS:
        return False
    return not any(
        tiles[other] in SPECIALS or tiles[other] <= number for other in _neighbours(cell) if other in tiles
    )


def _doubles_to(small: int, big: int) -> bool:
    """Is `big` `small` doubled 0 or more times?"""
    if big % small:
        return False
    times = big // small
    return times & (times - 1) == 0


def _split(tiles: Tiles) -> bool:
    """Are there empty cells between some tiles and the rest?"""
    return len(_group(next(iter(tiles)), tiles)) < len(tiles)


def _uneven(tiles: Tiles) -> bool:
    """Do the tiles up to some number t, in a group that touches, add up to
    no whole number of tiles of 2t, even with what its factor tiles can add?

    Until they pass t, such tiles can only merge with each other or with a
    factor tile next to them (the others are bigger), and they can't stay at
    t or below. So each one leaves as 2t or, multiplied by 4, as 4t: a
    multiple of 2t either way. A merge of two of them keeps the group's sum;
    a x2 tile adds the number it doubles, the smallest number doubled a few
    times and at most t, and a x4 tile adds three times such a number. So a
    group that is r short of a multiple of 2t, counted in smallest numbers,
    needs factor tiles that add up to at least as many ones in binary as r
    has: one for a x2 tile, two for a x4 tile (3 is 11). Factor tiles count
    as low for every t, which joins the groups they touch. Every number is
    the smallest doubled, which `solve` checks first, so this asks nothing on
    a board with a +2 tile."""
    if not _doubling(tiles):
        return False
    numbers = _numbers(tiles)
    smallest, largest = min(numbers), max(numbers)
    t = 2 * smallest  # for t = smallest, `_unpaired` asks more
    while t < largest:
        low = {cell for cell, number in tiles.items() if number in FACTORS or number <= t}
        while low:
            group = _group(next(iter(low)), low)
            low -= group
            ones = sum((FACTORS[tiles[cell]] - 1).bit_count() for cell in group if tiles[cell] in FACTORS)
            short = -sum(tiles[cell] for cell in group if tiles[cell] not in FACTORS) % (2 * t)
            if (short // smallest).bit_count() > ones:
                return True
        t *= 2
    return False


def _unpaired(tiles: Tiles) -> bool:
    """Can't each smallest tile get a partner of its own, a neighbour with
    its number or a special tile?

    Each smallest tile first merges with one of them, and a partner takes
    only one. Neighbours are on cells of different colours of a chessboard,
    so partners are a matching between the light and the dark cells, which
    grows one augmenting path at a time. If the smallest tiles on dark cells
    can all get partners, and so can those on light cells, one matching
    gives them all one (Mendelsohn and Dulmage's theorem)."""
    smallest = min(_numbers(tiles))
    cells = {cell for cell, number in tiles.items() if number == smallest}
    partners = cells | {cell for cell, number in tiles.items() if number in SPECIALS}
    if partners == cells and 2 * sum(sum(cell) % 2 for cell in cells) != len(cells):
        return True  # without special tiles, as many smallest tiles on dark cells as on light ones
    for colour in (0, 1):
        partner: dict[Cell, Cell] = {}  # a partner's cell -> the smallest tile it takes

        def pair(cell: Cell, tried: set[Cell]) -> bool:
            for other in _neighbours(cell):
                if other in partners and other not in tried:
                    tried.add(other)
                    if other not in partner or pair(partner[other], tried):
                        partner[other] = cell
                        return True
            return False

        if not all(pair(cell, set()) for cell in cells if sum(cell) % 2 == colour):
            return True
        if partners == cells:
            return False  # as many on both sides, and all of one side paired: all are
    return False


def _group(start: Cell, cells) -> set[Cell]:
    """The cells of `cells` that can be reached from `start` through neighbours in `cells`."""
    seen = {start}
    todo = [start]
    while todo:
        for other in _neighbours(todo.pop()):
            if other in cells and other not in seen:
                seen.add(other)
                todo.append(other)
    return seen


def _neighbours(cell: Cell) -> tuple[Cell, ...]:
    r, c = cell
    return (r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)
