import math

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from engines.sumbreak import DOUBLE, PLUS_TWO, QUADRUPLE, Puzzle
from engines.sumbreak.ocr import read_puzzle, scan
from tests.helpers import example

from .boards import SUMBREAK1, SUMBREAK4, SUMBREAK5, SUMBREAK8, SUMBREAK10, SUMBREAK11, SUMBREAK12, SUMBREAK13, SUMBREAK14, board
from .generator import random_puzzle
from .pictures import MARGIN, drawn


@pytest.mark.parametrize(
    "screenshot",
    [
        "sumbreak1.png",  # square tiles
        "sumbreak2.png",  # circles that grow with the number, which LinkedIn shows some guests
        "sumbreak3.png",  # circles on a high-resolution screen (devicePixelRatio 2)
    ],
)
def test_reads_the_board_drawn_with_squares_or_circles(screenshot):
    assert read_puzzle(example("sumbreak", screenshot)) == SUMBREAK1


def test_reads_square_tiles_on_a_high_resolution_screen():
    page = Image.open(example("sumbreak", "sumbreak1.png"))

    assert read_puzzle(page.resize((2 * page.width, 2 * page.height), Image.LANCZOS)) == SUMBREAK1


def test_an_emptied_cell_is_no_tile():
    assert read_puzzle(example("sumbreak", "sumbreak4.png")) == SUMBREAK4


@pytest.mark.parametrize(
    "screenshot",
    [
        "sumbreak5.png",  # "×2" in a greyish purple on a pale diamond, the × smaller than the 2
        "sumbreak6.png",  # the same board drawn with circles: x2 is a scalloped circle, its × 9 px across
    ],
)
@pytest.mark.parametrize("scale", [1, 2])
def test_reads_x2_tiles_as_tiles_that_double_not_as_a_2(screenshot, scale):
    page = Image.open(example("sumbreak", screenshot))
    page = page.resize((scale * page.width, scale * page.height), Image.LANCZOS)

    assert read_puzzle(page) == SUMBREAK5


@pytest.mark.parametrize(
    "screenshot",
    [
        "sumbreak8.png",  # squares
        "sumbreak9.png",  # circles, the 32's 3 so thin that it matched a 3 only 0.572 (issue #41)
    ],
)
@pytest.mark.parametrize("scale", [1, 1.5, 2])  # 1.5: a Windows screen scaled to 150%
def test_reads_a_4x4_board_with_numbers_of_three_digits(screenshot, scale):
    page = Image.open(example("sumbreak", screenshot))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page) == SUMBREAK8


@pytest.mark.parametrize("scale", [1, 1.5, 2])
def test_reads_a_x4_tile_as_a_tile_that_multiplies_by_4(scale):
    # The daily check of 2026-11-27 refused it as an unknown factor (issue #53).
    page = Image.open(example("sumbreak", "sumbreak10.png"))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page) == SUMBREAK10


@pytest.mark.parametrize(
    ("screenshot", "puzzle"),
    [
        ("sumbreak11.png", SUMBREAK11),  # 3x3
        ("sumbreak12.png", SUMBREAK12),  # 4x4, with empty cells drawn as small beige discs
    ],
)
@pytest.mark.parametrize("scale", [1, 1.5, 2])
def test_reads_a_plus2_tile_as_a_tile_that_adds_2(screenshot, puzzle, scale):
    # The daily check of 2026-12-06 refused it as a shape that is no tile
    # (issue #55): a purple diamond, which fills only half its box.
    page = Image.open(example("sumbreak", screenshot))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page) == puzzle


@pytest.mark.parametrize(
    ("screenshot", "puzzle"),
    [
        # The daily check of 2026-12-08 took them for a fourth and fifth row
        # (issue #57): a round 2 and a square 2, 20 px across, in a line of
        # text 1.2 and 1.3 cells below the last row, the round one in line
        # with the third column.
        ("sumbreak13.png", SUMBREAK13),
        # And so did that of 2026-12-10 (issue #68), on the code from before
        # the fix: the same note under another board, the square 2 in line
        # with the first column, whose last tile is a 2 too.
        ("sumbreak14.png", SUMBREAK14),
    ],
)
@pytest.mark.parametrize("scale", [1, 1.5, 2])
def test_small_tiles_in_a_note_below_the_board_are_not_part_of_it(screenshot, puzzle, scale):
    page = Image.open(example("sumbreak", screenshot))
    page = page.resize((round(scale * page.width), round(scale * page.height)), Image.LANCZOS)

    assert read_puzzle(page) == puzzle


def sumbreak5_with_its_top_x2_showing(sign: str) -> Image.Image:
    """sumbreak5.png with the 2 of its top x2 tile rubbed out, and for "x16"
    the 16 of the bottom left tile printed there instead, in the x2's ink.

    The 2 spans x 643-654, y 201-219 on a pale diamond, which reaches past
    x 670 there; the 16 spans x 496-518, y 465-483, and its ink is darker
    than 116."""
    pixels = np.asarray(Image.open(example("sumbreak", "sumbreak5.png")).convert("RGB")).copy()
    sixteen = pixels[465:484, 496:519].mean(axis=2) < 116
    pixels[199:222, 641:668] = (230, 191, 255)
    if sign == "x16":
        pixels[201:220, 643:666][sixteen] = (87, 55, 94)
    return Image.fromarray(pixels)


@pytest.mark.parametrize(
    "sign",
    [
        "x",  # as the result screen's icon shows it (sumbreak-result1.png)
        "x16",  # no board has shown one, so what it does is not known (x4 is, since sumbreak10.png)
    ],
)
def test_a_tile_with_a_sign_other_than_x2_is_refused_not_read_as_a_number(sign):
    with pytest.raises(ValueError, match=f"showing {sign} in row 1, column 2"):
        scan(sumbreak5_with_its_top_x2_showing(sign))


def sumbreak11_with_its_left_plus2_showing(sign: str) -> Image.Image:
    """sumbreak11.png with the 2 of its left +2 tile rubbed out, and for "+6"
    the 6 of the bottom middle tile printed there instead, in the +2's ink.

    The 2 spans x 512-521, y 334-347 on a purple diamond (214, 149, 255)
    around (509, 341), 35 px from its middle to a corner; the 6 spans x
    635-644, y 465-478, and its ink is darker than 115."""
    pixels = np.asarray(Image.open(example("sumbreak", "sumbreak11.png")).convert("RGB")).copy()
    two = pixels[334:348, 512:522]
    ink = two.reshape(-1, 3)[two.mean(axis=2).argmin()]
    six = pixels[465:479, 635:645].mean(axis=2) < 115
    pixels[332:350, 510:524] = (214, 149, 255)
    if sign == "+6":
        pixels[334:348, 512:522][six] = ink
    return Image.fromarray(pixels)


@pytest.mark.parametrize(
    "sign",
    [
        "+",  # a + alone
        "+6",  # no board has shown one, so what it does is not known
    ],
)
def test_a_tile_with_a_plus_and_no_known_addend_is_refused(sign):
    # On a diamond, which fills too little of its box to pass as a tile
    # unless it shows a known special tile.
    with pytest.raises(ValueError, match="row 2, column 1"):
        scan(sumbreak11_with_its_left_plus2_showing(sign))


def sumbreak5_with_its_16_showing(sign: str) -> Image.Image:
    """sumbreak5.png with the 16 of its bottom left tile rubbed out, and a +
    or a five-pointed star printed there instead, in the 16's ink.

    The 16 spans x 496-518, y 465-483 on a green tile; its ink is (18, 114, 7)
    at its darkest."""
    page = Image.open(example("sumbreak", "sumbreak5.png")).convert("RGB")
    draw = ImageDraw.Draw(page)
    draw.rectangle((493, 462, 521, 486), fill=(163, 241, 154))
    if sign == "+":
        draw.text((507, 474), "+", fill=(18, 114, 7), font=ImageFont.load_default(size=26), anchor="mm")
    else:  # points 10 px out, notches 4 px in
        radii = [10, 4] * 5
        points = [(507 + r * math.sin(k * math.pi / 5), 475 - r * math.cos(k * math.pi / 5)) for k, r in enumerate(radii)]
        draw.polygon(points, fill=(18, 114, 7))
    return page


@pytest.mark.parametrize(
    ("sign", "seen"),
    [
        ("+", r"\+"),  # known as a sign since +2 tiles (sumbreak11.png), but not alone
        ("star", "an unknown sign"),
    ],
)
@pytest.mark.parametrize("scale", [1, 2])
def test_a_tile_with_a_symbol_as_tall_as_digits_is_refused_not_read_as_the_nearest_digit(sign, seen, scale):
    # Before, the shared glyph reader answered with its nearest digit: + read as 1.
    page = sumbreak5_with_its_16_showing(sign)
    page = page.resize((scale * page.width, scale * page.height), Image.LANCZOS)

    with pytest.raises(ValueError, match=f"showing {seen} in row 3, column 1"):
        scan(page)


@pytest.mark.parametrize(
    ("screenshot", "middle", "pitch"),
    [
        # The top left square spans x 448-567 and y 149-268, and the next one
        # starts 132.5 px further on.
        ("sumbreak1.png", (507.5, 208.5), 132.5),
        # Measured on sumbreak2.png: the circles' middles are at x 509, 640,
        # 771 and y 210, 341, 472; this is the same page at twice the pixels.
        ("sumbreak3.png", (1018, 420), 262),
    ],
)
def test_finds_the_cells_where_the_mouse_must_go(screenshot, middle, pitch):
    grid = scan(example("sumbreak", screenshot)).grid

    assert grid.center(0, 0) == pytest.approx(middle, abs=2)
    assert grid.pitch == pytest.approx(pitch, abs=1)


@pytest.mark.parametrize("circles", [False, True])
@pytest.mark.parametrize("scale", [1, 2])
def test_reads_a_large_board_with_empty_cells(circles, scale):
    numbers = [list(row) for row in random_puzzle(6, 6, seed=1, spread=3).numbers]
    numbers[0][0] = numbers[2][3] = numbers[5][5] = None
    puzzle = Puzzle(tuple(tuple(row) for row in numbers))

    seen = scan(drawn(puzzle, circles, scale))

    assert seen.puzzle == puzzle
    assert seen.grid.center(0, 0) == pytest.approx(((MARGIN + 32) * scale, (MARGIN + 32) * scale), abs=1)


X2_BOARD = random_puzzle(6, 6, seed=1, spread=3, doubles=4)
X4_BOARD = random_puzzle(6, 6, seed=1, spread=3, doubles=2, quadruples=2)


@pytest.mark.parametrize("puzzle", [X2_BOARD, X4_BOARD], ids=["x2", "x2 and x4"])
@pytest.mark.parametrize(
    ("circles", "star"),
    [
        (False, None),  # a square with a pale diamond
        (True, 0.85),  # a starburst, whose points may be shallow
        (True, 0.7),  # or deep: it fills too little of its box to pass as a tile
    ],
)
@pytest.mark.parametrize("scale", [1, 2])
def test_reads_x2_and_x4_tiles_on_a_large_board(puzzle, circles, star, scale):
    assert read_puzzle(drawn(puzzle, circles, scale, star=star)) == puzzle


# With 3, 6 and 14, as sumbreak11 has 3 and 6. Seed 1 has a 63, whose 6 and
# 3 Pillow's 12 px font draws touching, as LinkedIn's font doesn't.
PLUS2_BOARD = random_puzzle(6, 6, seed=4, spread=3, doubles=1, quadruples=1, pluses=4)


@pytest.mark.parametrize("circles", [False, True])
@pytest.mark.parametrize("scale", [1, 2])
def test_reads_plus2_tiles_on_a_large_board_with_numbers_that_are_no_power_of_2(circles, scale):
    assert any(n not in (PLUS_TWO, DOUBLE, QUADRUPLE) and n & (n - 1) for row in PLUS2_BOARD.numbers for n in row)

    assert read_puzzle(drawn(PLUS2_BOARD, circles, scale)) == PLUS2_BOARD


@pytest.mark.parametrize("scale", [1, 2])
def test_a_shape_on_a_cell_that_is_no_tile_is_refused_not_read_as_an_empty_cell(scale):
    # A starburst so spiky that it fills a third of its box, like no tile seen.
    row, col = next((r, c) for r, line in enumerate(X2_BOARD.numbers) for c, tile in enumerate(line) if tile == DOUBLE)

    with pytest.raises(ValueError, match=f"row {row + 1}, column {col + 1}"):
        scan(drawn(X2_BOARD, circles=True, scale=scale, star=0.4))


def test_coloured_things_above_the_board_are_not_part_of_it():
    # A signed-in member's top bar has LinkedIn's blue logo, a red dot and a
    # round photo in a row, and they may sit right above columns of tiles.
    puzzle = random_puzzle(4, 4, seed=1, spread=3)
    page = drawn(puzzle)
    draw = ImageDraw.Draw(page)
    x = MARGIN + 1.5 * 96  # above the middle of the second column (4 columns of 96 px)
    draw.rounded_rectangle((20, 20, 70, 70), radius=6, fill=(10, 102, 194))
    draw.ellipse((x - 25, 20, x + 25, 70), fill=(233, 30, 99))
    draw.ellipse((x + 2 * 96 - 20, 25, x + 2 * 96 + 20, 65), fill=(204, 16, 34))  # above the fourth

    assert read_puzzle(page) == puzzle


@pytest.mark.parametrize("scale", [1, 2])
def test_small_tiles_in_line_with_columns_just_below_a_4x4_board_are_not_part_of_it(scale):
    # On sumbreak13.png the note's tiles are 20 px across, 0.15 of a 3x3
    # board's cell and 87 px below its bottom edge. LinkedIn's 4x4 board is
    # as tall, so there they would be 0.2 of a cell across, and 1.4 cells
    # below the last row's middles: close enough to link, were they as big
    # as tiles.
    puzzle = random_puzzle(4, 4, seed=1, spread=3)
    page = drawn(puzzle, circles=True, scale=scale)
    draw = ImageDraw.Draw(page)
    pitch, below = 96 * scale, (MARGIN + 4 * 96) * scale  # 4 columns of 96 px
    fill, ink = (103, 195, 255), (0, 77, 127)  # a 2's colours
    font = ImageFont.load_default(size=9 * scale)
    for column, at, shape in ((2, 1.25, draw.ellipse), (0, 1.45, draw.rectangle)):
        x, y = MARGIN * scale + (column + 0.5) * pitch, below + (at - 0.5) * pitch
        shape((x - 10 * scale, y - 10 * scale, x + 10 * scale, y + 10 * scale), fill=fill)
        draw.text((x, y), "2", fill=ink, font=font, anchor="mm")

    assert read_puzzle(page) == puzzle


def test_a_board_with_a_single_tile_left_is_no_board():
    # What LinkedIn shows for a moment after the last merge
    with pytest.raises(ValueError):
        scan(drawn(board("128")))


def test_the_result_screen_is_no_board():
    # Its Sumbreak icon is a 2x2 board of numbers; no real board is that small.
    with pytest.raises(ValueError):
        scan(example("sumbreak", "sumbreak-result1.png"))
