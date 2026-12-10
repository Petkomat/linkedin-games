import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from engines.vision import Unreadable, read_letter, read_number, split_glyphs


AT_LEAST = 0.58  # the match Sumbreak asks for


def printed(text: str, size: int) -> np.ndarray:
    """`text` printed in Pillow's font, `size` px, as a 0..1 map of its ink."""
    font = ImageFont.load_default(size=size)
    canvas = Image.new("L", (size * (len(text) + 2), 2 * size), 0)
    ImageDraw.Draw(canvas).text((size // 2, size // 4), text, fill=255, font=font)
    return np.asarray(canvas, dtype=float) / 255


def drawn(text: str) -> np.ndarray:
    """A glyph drawn in text, # for ink, as a 0..1 map of its ink."""
    return np.array([[ch == "#" for ch in row] for row in text.split()], dtype=float)


def with_stray_pixel(glyph: np.ndarray, side: str) -> np.ndarray:
    """`glyph` with a pixel of ink one column outside its box, on its second
    row: anti-aliasing that crossed the ink threshold."""
    padded = np.pad(glyph, ((0, 0), (1, 0) if side == "left" else (0, 1)))
    padded[1, 0 if side == "left" else -1] = 1.0
    return padded


# Letters as LinkedIn prints them. LINUX_ ones are from wend4.png, the Wend of
# 2026-12-10 in Chrome on Linux as the daily guest check sees it, bolder and
# wider than Pillow's; WINDOWS_ ones from wend1.png, in Chrome on Windows.
# Each is changed as a different screen or font weight would draw it.
LINUX_O_SMALL = drawn("""
    ....#####....
    ..#########..
    .###########.
    ####.....###.
    ###......####
    ###.......###
    ###.......###
    ###.......###
    ###......####
    ####.....####
    .####...####.
    .##########..
    ...#######...
""")  # shrunk to 3/4, as on a smaller screen
LINUX_O_LIGHT = drawn("""
    ....#######...
    ...#########..
    ..###########.
    .####....#####
    .####.....####
    ####......####
    ####......####
    ####......####
    .####.....####
    .####.....####
    .#####..#####.
    ..###########.
    ...########...
    ......###.....
""")  # shrunk to 3/4 and printed lighter


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("o", [LINUX_O_SMALL, LINUX_O_LIGHT], ids=["small", "light"])
def test_a_stray_pixel_beside_an_o_does_not_make_it_a_q(o, side):
    # The pixel widens the glyph's box by a column, so the descriptor sees the
    # O's outline on that side, and Pillow's Q matched that best. Nor may it
    # move where the O's bottom is split into left and right.
    assert read_letter(o) == "O"
    assert read_letter(with_stray_pixel(o, side)) == "O"


# wend1.png's N, from LinkedIn in Chrome on Windows, printed darker: its left
# stem is a column thicker than its right.
WINDOWS_N_DARK = drawn("""
    ####........##
    ####........##
    #####.......##
    ######......##
    ###.##......##
    ###.###.....##
    ###..###....##
    ###...##....##
    ###...###...##
    ###....###..##
    ###.....##..##
    ###.....###.##
    ###......#####
    ###......#####
    ###.......####
    ###........###
    ###.........##
""")


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_stray_pixel_beside_an_n_does_not_make_it_an_m(side):
    # The pixel moves the middle of the glyph's box by half a pixel. Measured
    # from there, this lopsided N's ink lay as an M's does.
    assert read_letter(WINDOWS_N_DARK) == "N"
    assert read_letter(with_stray_pixel(WINDOWS_N_DARK, side)) == "N"


LINUX_N_BLACK = drawn("""
    .######.....#####.
    ########...#######
    ########...#######
    #########..#######
    #########..#######
    ##########.#######
    ##########.#######
    ##################
    ##################
    ##################
    ##################
    ##################
    ##################
    #######.##########
    #######.##########
    #######..#########
    #######..#########
    #######...########
    #######...########
    .#####.....######.
""")  # wend4.png's N printed lighter, then a pixel bolder all round, as in a black weight


def test_a_black_n_is_not_an_m():
    # Its middle is nearly solid ink. The diagonal shows only in the slits
    # beside it, which leave each column's ink a little lower than the last.
    assert read_letter(LINUX_N_BLACK) == "N"


# DejaVu Sans Bold at 16 px: an M 12 px high, 2/3 of the daily check's.
LINUX_M_SMALL = drawn("""
    ####.....####
    #####....####
    #####....####
    ######..#####
    ######..#####
    ###.######.##
    ###..####..##
    ###..####..##
    ###..####..##
    ###...##...##
    ###........##
    ###........##
""")


def test_a_small_m_is_not_an_n():
    # Its middle third is three columns, so its V looks lopsided there and its
    # ink seems to sink. The shape can't tell; its HOG, M 0.71 against N 0.43,
    # can.
    assert read_letter(LINUX_M_SMALL) == "M"


LINUX_C_THIN = drawn("""
    ....#########
    ...##########
    ..####.......
    .####........
    .###.........
    ####.........
    ###..........
    ###..........
    ###..........
    ###..........
    ####.........
    .###.........
    .####........
    ..####.......
    ...##########
    .....########
""")  # wend4.png's C printed lighter and a pixel thinner, as in a lighter weight


def test_a_thin_c_is_not_a_g():
    # Its HOG matched Pillow's G and C both 0.723, the G a thousandth better.
    # A G's bar puts ink at the bottom right, where a C has only its lower end.
    assert read_letter(LINUX_C_THIN) == "C"


# DejaVu Sans Bold, the font Chrome on Linux prints Wend in, at 22 px: a G
# 16 px high, smaller than the daily check's (18 px).
LINUX_G_SMALL = drawn("""
    ......#######..
    ...############
    ..#####.....###
    .#####........#
    .####..........
    #####..........
    ####...........
    ####.....######
    ####.....######
    ####........###
    #####.......###
    .####.......###
    .#####......###
    ..#####....####
    ...############
    .....########..
""")


def test_a_g_whose_bar_is_at_its_middle_is_not_a_c():
    # The bar lies on the line between the top and bottom halves, so whether
    # it counts as bottom ink is a matter of a fraction of a pixel.
    assert read_letter(LINUX_G_SMALL) == "G"


@pytest.mark.parametrize("size", [20, 40, 64])
@pytest.mark.parametrize("letter", "MNCGOQ")
def test_still_reads_pillows_own_letters_that_look_alike(letter, size):
    # Smaller, Pillow's Q is 10 px high and its tail one pixel: it read as an O
    # before the shape tests too.
    assert read_letter(printed(letter, size)) == letter


@pytest.mark.parametrize("size", [14, 20, 40])
def test_reads_numbers_and_letters(size):
    assert read_number(printed("1024", size), at_least=AT_LEAST) == 1024
    assert read_number(printed("3579", size), at_least=AT_LEAST) == 3579
    assert read_number(printed("68", size), at_least=AT_LEAST) == 68
    assert read_letter(printed("R", size)) == "R"
    assert read_letter(printed("W", size)) == "W"


@pytest.mark.parametrize("size", [14, 20, 40])
@pytest.mark.parametrize("sign", ["+", "=", "%", "<"])
def test_a_sign_that_matches_no_digit_well_enough_is_refused_not_read_as_the_nearest_digit(sign, size):
    with pytest.raises(Unreadable):
        read_number(printed(sign, size), at_least=AT_LEAST)


@pytest.mark.parametrize("size", [14, 20, 40])
def test_a_number_with_a_sign_among_its_digits_is_refused(size):
    with pytest.raises(Unreadable):
        read_number(printed("1+2", size), at_least=AT_LEAST)


def test_without_a_match_asked_for_every_glyph_is_read_as_its_nearest_digit():
    # What every game but Sumbreak gets: a thin real 3 (zip3.png) must not be
    # refused, so a sign is read as a digit too.
    assert isinstance(read_number(printed("+", 20)), int)


def test_reads_a_1_with_a_slab_foot():
    # The ink of a 1 on sumbreak2.png, where LinkedIn draws tiles as circles:
    # small, and with a foot that Pillow's 1 hasn't got.
    one = drawn("""
        .####....
        #####....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        ...##....
        .#######.
        #########
    """)

    assert read_number(one, at_least=AT_LEAST) == 1


def test_reads_a_j_that_drops_below_the_line():
    # The ink of the J on wend4.png, from LinkedIn in Chrome on Linux: a stem
    # that goes on below the line and turns left. Pillow's J sits on the line
    # and curls round, so it matched only 0.12 and the J was read as an I.
    j = drawn(
        18 * "...##### "
        + """
        ...####.
        #######.
        ######..
        ######..
        ###.....
    """
    )

    assert read_letter(j) == "J"


@pytest.mark.parametrize("size", [14, 20, 40])
def test_still_reads_pillows_own_i_and_j(size):
    assert read_letter(printed("I", size)) == "I"
    assert read_letter(printed("J", size)) == "J"


def test_a_refusal_is_a_value_error_the_games_already_treat_as_no_board():
    assert issubclass(Unreadable, ValueError)


def test_blank_ink_is_still_no_number():
    assert read_number(np.zeros((20, 20)), at_least=AT_LEAST) is None


# Ink 12 rows high: a glyph 10 tall in columns 2-3, a mark 5 tall in columns
# 6-8 (as the x of a x2 is beside its 2), a speck in column 11, and another
# glyph 10 tall in columns 14-15.
INK = np.zeros((12, 18), dtype=bool)
INK[1:11, 2:4] = True
INK[4:9, 6:9] = True
INK[6, 11] = True
INK[1:11, 14:16] = True


def test_cuts_ink_into_glyphs_at_empty_columns_left_to_right_each_cut_to_its_box():
    glyphs = split_glyphs(INK, speck=0.3)

    assert [left for left, _ in glyphs] == [2, 6, 14]
    assert [glyph.shape for _, glyph in glyphs] == [(10, 2), (5, 3), (10, 2)]
    assert all(glyph.all() for _, glyph in glyphs)


def test_drops_glyphs_shorter_than_a_share_of_the_tallest():
    # Digits are as tall as each other; by default anything under 0.6 of them goes.
    assert [left for left, _ in split_glyphs(INK)] == [2, 14]


def test_no_ink_is_no_glyphs():
    assert split_glyphs(np.zeros((5, 5))) == []
