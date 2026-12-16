import numpy as np
import pytest
from PIL import Image

from engines.wend import Puzzle, read_puzzle
from tests.helpers import example

from .boards import WEND1, WEND2, WEND4

EXAMPLES = [("wend1.png", WEND1), ("wend2.png", WEND2), ("wend4.png", WEND4)]


@pytest.mark.parametrize(("screenshot", "board"), EXAMPLES)
def test_finds_the_grey_cells(screenshot, board):
    puzzle = read_puzzle(example("wend", screenshot))

    assert [[letter is None for letter in row] for row in puzzle.letters] == [
        [letter is None for letter in row] for row in board
    ]


@pytest.mark.parametrize(("screenshot", "board"), EXAMPLES)
def test_reads_the_letters(screenshot, board):
    puzzle = read_puzzle(example("wend", screenshot))

    assert puzzle.letters == board


@pytest.mark.parametrize("scale", [1.25, 1.5, 1.75, 2, 2.5, 3])
def test_reads_the_linux_font_enlarged_as_on_a_high_resolution_screen(scale):
    # wend4.png is LinkedIn in Chrome on Linux, as the daily guest check sees
    # it, with bolder, wider letters than Pillow's: a J that drops below the
    # line and turns left, an M whose V stops short of the line, a wide C and
    # O. Enlarged 1.5 times, the M read as an N.
    page = Image.open(example("wend", "wend4.png"))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page) == Puzzle(WEND4, lengths=(4, 4, 4, 4, 4))


@pytest.mark.parametrize("gamma", [1.5, 2])
def test_reads_the_linux_font_printed_lighter(gamma):
    # The board as the daily check takes it, with every shade lighter: thinner
    # letters, whose anti-aliased edges cross the ink threshold elsewhere. Two
    # stray pixels beside an O widened its box, and the O read as a Q.
    page = np.asarray(Image.open(example("wend", "wend4.png")).convert("RGB"), dtype=float) / 255
    page = Image.fromarray((255 * page**gamma).round().astype(np.uint8))

    assert read_puzzle(page).letters == WEND4


@pytest.mark.parametrize(
    ("screenshot", "lengths"), [("wend2.png", (3, 4, 5, 6)), ("wend4.png", (4, 4, 4, 4, 4))]
)
def test_reads_the_word_lengths_from_the_squares_below_the_board(screenshot, lengths):
    puzzle = read_puzzle(example("wend", screenshot))

    assert puzzle.lengths == lengths


@pytest.mark.parametrize(
    ("screenshot", "lengths", "scale"),
    # wend4 at Chrome's zoom levels; wend2, taken at device pixel ratio 2, at
    # ratios 1, 1.25, 1.5 and 1.75.
    [("wend4.png", (4, 4, 4, 4, 4), scale) for scale in (0.67, 0.8, 0.9, 1.1)]
    + [("wend2.png", (3, 4, 5, 6), scale) for scale in (0.5, 0.625, 0.75, 0.875)],
)
def test_reads_the_word_lengths_at_any_zoom(screenshot, lengths, scale):
    # Below the squares, the outlined "How to play" box has a light grey
    # border with rounded corners, and anti-aliased letters. Resized, a corner
    # or a letter's edge left a speck of grey as wide as it was tall, and it
    # was read as a word of one letter.
    page = Image.open(example("wend", screenshot))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page).lengths == lengths
