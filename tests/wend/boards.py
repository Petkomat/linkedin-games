"""Boards shared by the wend tests."""

from engines.wend import Word
from tests.helpers import text_grid


def letters(text: str) -> tuple[tuple[str | None, ...], ...]:
    """One letter per tile, '#' for a grey (blocked) cell (see `text_grid`)."""
    return tuple(tuple(None if ch == "#" else ch for ch in row) for row in text_grid(text))


# Typed in from examples/wend/wend1.png. Its list of word lengths is cropped
# off; the words found by hand are 3, 4, 5 and 6 letters long.
WEND1 = letters("""
    W I S D O
    W # # # M
    I N # E N
    F # # # O
    O U N D D
""")

# Typed in from examples/wend/wend2.png: words of 3, 4, 5 and 6 letters.
WEND2 = letters("""
    W # # # E
    I A E N N
    N L # G I
    G I H O L
    N # # # D
""")

# Solved by hand: the top row bends down into WISDOM, FOUND runs along the
# bottom, and DONE climbs the right edge.
WEND1_ANSWER = {
    Word("WIN", ((1, 0), (2, 0), (2, 1))),
    Word("DONE", ((4, 4), (3, 4), (2, 4), (2, 3))),
    Word("FOUND", ((3, 0), (4, 0), (4, 1), (4, 2), (4, 3))),
    Word("WISDOM", ((0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 4))),
}

# Solved by hand. The H can only join O, so it starts HOLD; that leaves W-I-N
# in the corner, ALIGN around the L, and ENGINE on the right.
WEND2_ANSWER = {
    Word("WIN", ((0, 0), (1, 0), (2, 0))),
    Word("HOLD", ((3, 2), (3, 3), (3, 4), (4, 4))),
    Word("ALIGN", ((1, 1), (2, 1), (3, 1), (3, 0), (4, 0))),
    Word("ENGINE", ((1, 2), (1, 3), (2, 3), (2, 4), (1, 4), (0, 4))),
}

# LinkedIn's Wend of 2026-11-10, typed in from the user's screenshot: words of
# 3, 4, 5 and 7 letters. The solver tries BOD, ESS and NAH on the way. The
# first live run left ESS on the board, and the SETS drag then turned it into
# TESS.
WEND3 = letters("""
    B H A I R
    O D N I P
    U N A E #
    E T T # #
    S S # # #
""")
WEND3_ANSWER = {
    Word("BOUND", ((0, 0), (1, 0), (2, 0), (2, 1), (1, 1))),
    Word("HAIRPIN", ((0, 1), (0, 2), (0, 3), (0, 4), (1, 4), (1, 3), (1, 2))),
    Word("EAT", ((2, 3), (2, 2), (3, 2))),
    Word("SETS", ((4, 0), (3, 0), (3, 1), (4, 1))),
}

# Typed in from examples/wend/wend4.png (LinkedIn's Wend of 2026-12-10, as the
# daily guest check saw it; wend3.png is skipped because WEND3 above already
# has that number): five words of 4 letters. The grey cells are now one piece
# with a thick outline, and the board has a J, which was read as an I.
WEND4 = letters("""
    O Z E N C
    O # # I E
    Z Z # Z Z
    A S # # A
    J I Z E M
""")

# Solved by hand. The C has only N and E next to it, so it ends ZINC; the S
# has only I left, so SIZE; then JAZZ up the left edge, OOZE in the corner
# and MAZE up the right edge.
WEND4_ANSWER = {
    Word("OOZE", ((1, 0), (0, 0), (0, 1), (0, 2))),
    Word("ZINC", ((2, 3), (1, 3), (0, 3), (0, 4))),
    Word("JAZZ", ((4, 0), (3, 0), (2, 0), (2, 1))),
    Word("SIZE", ((3, 1), (4, 1), (4, 2), (4, 3))),
    Word("MAZE", ((4, 4), (3, 4), (2, 4), (1, 4))),
}
