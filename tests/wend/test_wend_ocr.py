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


def test_reads_a_j_that_drops_below_the_line_on_a_high_resolution_screen():
    # wend4.png is LinkedIn in Chrome on Linux, whose J drops below the line
    # and turns left; Pillow's J sits on the line and curls round. Enlarged
    # 1.5 times instead, its M reads as an N (see engines/wend/README.md).
    page = Image.open(example("wend", "wend4.png"))
    page = page.resize((2 * page.width, 2 * page.height), Image.LANCZOS)

    assert read_puzzle(page) == Puzzle(WEND4, lengths=(4, 4, 4, 4, 4))


@pytest.mark.parametrize(
    ("screenshot", "lengths"), [("wend2.png", (3, 4, 5, 6)), ("wend4.png", (4, 4, 4, 4, 4))]
)
def test_reads_the_word_lengths_from_the_squares_below_the_board(screenshot, lengths):
    puzzle = read_puzzle(example("wend", screenshot))

    assert puzzle.lengths == lengths
