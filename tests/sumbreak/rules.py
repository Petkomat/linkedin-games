"""Sumbreak's rules, as a check on any list of merges, for boards with many solutions."""

from __future__ import annotations

from engines.sumbreak import Merge, Puzzle

TIMES = {"x2": 2, "x4": 4}
PLUS = {"+2": 2}


def merged(dragged, onto):
    """What a merge leaves on the cell it is dropped on, as tried on LinkedIn
    on 2026-11-20: two equal numbers add up, and a x2 tile doubles the number
    it meets, whichever of them is dragged. A x4 tile (2026-11-27) multiplies
    it by 4 the same way, and a +2 tile (2026-12-06) adds 2 to it. Two such
    tiles don't merge."""
    special = TIMES.keys() | PLUS.keys()
    assert dragged in special or onto in special or dragged == onto, f"{dragged} and {onto} don't merge"
    assert not (dragged in special and onto in special), f"{dragged} and {onto} don't merge"
    if dragged in special:
        dragged, onto = onto, dragged  # the number is `dragged` now; the sum stays on the target all the same
    if onto in TIMES:
        return TIMES[onto] * dragged
    if onto in PLUS:
        return PLUS[onto] + dragged
    return dragged + onto


def tiles_after(puzzle: Puzzle, merges: list[Merge]) -> dict[tuple[int, int], int | str]:
    """The tiles left after making `merges` in order, failing on any merge the
    game wouldn't take."""
    tiles = puzzle.tiles()
    for merge in merges:
        (r1, c1), (r2, c2) = merge.source, merge.target
        assert abs(r1 - r2) + abs(c1 - c2) == 1, f"{merge}: not neighbours"
        assert merge.source in tiles and merge.target in tiles, f"{merge}: an empty cell"
        tiles[merge.target] = merged(tiles.pop(merge.source), tiles[merge.target])
    return tiles


def assert_is_solution(puzzle: Puzzle, merges) -> None:
    """Fail unless `merges` leave one tile on the board."""
    assert merges is not None
    assert len(tiles_after(puzzle, merges)) == 1, "one tile must remain"
