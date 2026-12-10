"""Boards shared by the Sumbreak tests."""

from __future__ import annotations

from engines.sumbreak import SPECIALS, Puzzle


def board(text: str) -> Puzzle:
    """A board typed as numbers separated by spaces, one line per row; "." is an
    empty cell, "x2" a tile that doubles what it merges with, "x4" one that
    multiplies it by 4 and "+2" one that adds 2 to it."""
    return Puzzle(
        tuple(
            tuple(None if word == "." else word if word in SPECIALS else int(word) for word in line.split())
            for line in text.strip().splitlines()
            if line.strip()
        )
    )


# Typed in from examples/sumbreak/sumbreak1.png, the first daily board
# (2026-11-18). sumbreak2.png and sumbreak3.png show the same board with
# circles for tiles, which LinkedIn shows some guests instead of squares.
SUMBREAK1 = board("""
     1  1 64
     4  2 32
     4  4 16
""")

# Typed in from examples/sumbreak/sumbreak4.png: sumbreak1 three merges on,
# with two empty cells. The 4 on top has no neighbour left that it could ever
# merge with: a dead end, played on purpose to try the controls.
SUMBREAK4 = board("""
     .  4 64
     4  . 32
     4  4 16
""")

# Typed in from examples/sumbreak/sumbreak5.png, the daily board of
# 2026-11-20. Its two purple tiles show "x2" ("Multiply by 2" to a screen
# reader), and one cell is empty from the start. A guest won it with 7 merges
# ending in 32.
SUMBREAK5 = board("""
     1 x2  1
     .  4  1
    16 x2  4
""")

# Typed in from examples/sumbreak/sumbreak8.png, the daily board of
# 2026-11-22: the first 4x4 board, and the first with numbers of three
# digits. sumbreak9.png shows it to another guest with circles, which stop
# growing at 128, 0.9 of a cell across, so the big ones don't touch.
SUMBREAK8 = board("""
     1  1  1 512
     1  4  1 256
     2  8  1 128
     4  8 32  64
""")

# Typed in from examples/sumbreak/sumbreak10.png, the daily board of
# 2026-11-27, which the daily guest check refused (issue #53): the first x4
# tile, a purple scalloped circle with "×4" on it. Without multiplying, its
# numbers add up to 58; a x4 tile on a 2 adds 6, which makes 64.
SUMBREAK10 = board("""
     1  1  2
     8 x4  2
    32  8  4
""")

# Typed in from examples/sumbreak/sumbreak11.png, the daily board of
# 2026-12-06, which the daily guest check refused (issue #55): the first +2
# tiles, purple diamonds with "+2" on them, and the first numbers that are no
# 1 doubled, 3 and 6. Without the +2 tiles its numbers add up to 20; with
# them, 24.
SUMBREAK11 = board("""
     1  1  1
    +2  2 +2
     3  6  6
""")

# Typed in from examples/sumbreak/sumbreak12.png: what another guest saw on
# 2026-12-06 (Sumbreak #19), a 4x4 board with three empty cells, small beige
# discs, and four +2 tiles. Its numbers add up to 92; with the +2 tiles, 100.
# The guest player won it.
SUMBREAK12 = board("""
     .  1  3  .
     1  1 +2  5
     1 +2  6 +2
     . 50 +2 24
""")

# Typed in from examples/sumbreak/sumbreak13.png, the daily board of
# 2026-12-08, which the daily guest check refused (issue #57). The board is
# nothing new: circles, and a x2 tile drawn as a spiky starburst. Below it,
# a note says that Sumbreak "is getting a glow up", with a small round 2 and
# a small square 2 in its text, which were taken for tiles of the board. Its
# numbers add up to 30; the x2 tile on a 2 adds 2, which makes 32.
SUMBREAK13 = board("""
     1  1  2
     4 x2  2
     8  8  4
""")

# Typed in from examples/sumbreak/sumbreak14.png, the daily board of
# 2026-12-10 (Sumbreak #22), which the daily guest check refused (issue #68).
# That check ran on the code from before the fix for sumbreak13. Circles, and
# the same note below the board: its square 2 is in line with the first
# column, whose last tile is a 2 too. Its numbers add up to 16.
SUMBREAK14 = board("""
     1  2  1
     1  2  1
     2  2  4
""")
