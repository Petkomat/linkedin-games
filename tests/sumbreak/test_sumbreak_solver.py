import pytest

from engines.sumbreak import DOUBLE, PLUS_TWO, QUADRUPLE, solve
from tests.helpers import solve_within

from .boards import SUMBREAK1, SUMBREAK5, SUMBREAK8, SUMBREAK10, SUMBREAK11, SUMBREAK12, SUMBREAK13, SUMBREAK14, board
from .generator import random_puzzle
from .rules import assert_is_solution, tiles_after


def test_solves_the_sumbreak1_example():
    merges = solve(SUMBREAK1)

    assert_is_solution(SUMBREAK1, merges)
    assert len(merges) == 8


def test_solves_the_sumbreak5_example_whose_x2_tiles_double_what_they_meet():
    # 1 x2 1 / . 4 1 / 16 x2 4: the numbers add up to 27, so only doubling
    # makes one tile of them. A guest won it with 32 left.
    merges = solve(SUMBREAK5)

    assert list(tiles_after(SUMBREAK5, merges).values()) == [32]


def test_solves_the_sumbreak8_example_the_first_4x4_board():
    merges = solve(SUMBREAK8)

    assert_is_solution(SUMBREAK8, merges)
    assert list(tiles_after(SUMBREAK8, merges).values()) == [1024]


def test_solves_the_sumbreak10_example_whose_x4_tile_multiplies_what_it_meets_by_4():
    # 1 1 2 / 8 x4 2 / 32 8 4: the numbers add up to 58, so the x4 tile must
    # take a 2 (the two 1s merged), which adds 6 and makes 64.
    merges = solve(SUMBREAK10)

    assert list(tiles_after(SUMBREAK10, merges).values()) == [64]


def test_solves_the_sumbreak11_example_whose_plus2_tiles_add_2_to_what_they_meet():
    # 1 1 1 / +2 2 +2 / 3 6 6: 3 and 6 are no 1 doubled, and the numbers add
    # up to 20. The +2 tiles add 4, which makes 24: 12 + 12.
    merges = solve(SUMBREAK11)

    assert list(tiles_after(SUMBREAK11, merges).values()) == [24]


def test_solves_the_sumbreak12_example_with_four_plus2_tiles_on_4x4():
    # Its numbers add up to 92, and its four +2 tiles add 8: 100.
    merges = solve(SUMBREAK12)

    assert list(tiles_after(SUMBREAK12, merges).values()) == [100]


def test_solves_the_sumbreak13_example_whose_x2_tile_is_a_starburst():
    # 1 1 2 / 4 x2 2 / 8 8 4: the numbers add up to 30, so the x2 tile must
    # take a 2, which adds 2 and makes 32.
    merges = solve(SUMBREAK13)

    assert_is_solution(SUMBREAK13, merges)
    assert list(tiles_after(SUMBREAK13, merges).values()) == [32]


def test_solves_the_sumbreak14_example():
    # 1 2 1 / 1 2 1 / 2 2 4: the numbers add up to 16.
    merges = solve(SUMBREAK14)

    assert_is_solution(SUMBREAK14, merges)
    assert list(tiles_after(SUMBREAK14, merges).values()) == [16]


@pytest.mark.parametrize(
    "text",
    [
        "+2 1 3",  # only the +2 tile dragged onto the 1 leaves its 3 next to the 3
        "1 +2 \n . 3",  # only the 1 dragged onto the +2 tile leaves its 3 next to the 3
        "3 3 +2 8",  # 3 + 3 meets the +2 tile, which makes 8 of their 6
        "12 x2 3 +2 1",  # numbers that are no 1 doubled: 1 + 2 = 3, 3 + 3 = 6, 6 x 2 = 12, 12 + 12
    ],
)
def test_a_plus2_tile_adds_2_to_any_number_next_to_it_either_way_round(text):
    puzzle = board(text)

    assert_is_solution(puzzle, solve(puzzle))


@pytest.mark.parametrize(
    "text",
    [
        "1 2 \n 2 1",  # the 1s only touch at a corner
        "1 1 1",  # an odd 1 out: 3 is no 2, 4, 8, ...
        "2 2 . 4",  # the 4 sits across an empty cell from the 2s
        "4 x2 1",  # a x2 tile doubles one number, and then 8 and 1 or 4 and 2 are left
        "x2 x2",  # no board has shown that two x2 tiles merge, so they never are
        "4 x4 2",  # a x4 tile makes 8 of the 2 or 16 of the 4, never 4 of the 2
        "x2 x4",  # nor that a x2 and a x4 tile merge
        "+2 x2",  # nor that a +2 tile merges with any of them
        "1 3",  # without a +2 tile, numbers with different odd parts never meet
        "+2 1 4",  # a +2 tile makes 3 of the 1 or 6 of the 4, never a pair
    ],
)
def test_a_board_that_cant_end_in_one_tile_has_no_solution(text):
    assert solve(board(text)) is None


@pytest.mark.parametrize(
    "text",
    [
        "x4 2 8",  # only the x4 tile dragged onto the 2 leaves its 8 next to the 8
        "1 x4 \n . 4",  # only the 1 dragged onto the x4 tile leaves its 4 next to the 4
        "1 1 x4 8",  # 1 + 1 meets the x4 tile, which makes 8 of their 2
        "x4 1 4 8",  # the 1 is 3 short of a 4: one x4 tile adds as much as two x2 tiles could
    ],
)
def test_a_x4_tile_multiplies_any_number_next_to_it_by_4_either_way_round(text):
    puzzle = board(text)

    assert_is_solution(puzzle, solve(puzzle))


@pytest.mark.parametrize(
    "text",
    [
        "x2 1 2",  # only the x2 tile dragged onto the 1 leaves its 2 next to the 2
        "1 x2 \n . 2",  # only the 1 dragged onto the x2 tile leaves its 2 next to the 2
        "8 x2 \n 4 4",  # 4 + 4 meets the 8, and x2 doubles their 16
    ],
)
def test_a_x2_tile_merges_with_any_number_next_to_it_either_way_round(text):
    puzzle = board(text)

    assert_is_solution(puzzle, solve(puzzle))


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize(("n", "seconds"), [(3, 1.0), (5, 1.0), (7, 1.0), (8, 3.0)])
def test_solves_random_boards_small_and_large_quickly(n, seconds, seed):
    # The boards are crowded with small numbers, which pair up in the most ways.
    puzzle = random_puzzle(n, n, seed)

    assert_is_solution(puzzle, solve_within(solve, puzzle, seconds))


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize(("n", "doubles", "seconds"), [(3, 2, 1.0), (5, 3, 1.0), (7, 6, 2.0), (8, 8, 3.0)])
def test_solves_random_boards_with_x2_tiles_small_and_large_quickly(n, doubles, seconds, seed):
    # sumbreak5 has 2 on 3x3. A x2 tile goes with any number, so the more of
    # them, the more ways to try: an eighth of the cells on big boards.
    puzzle = random_puzzle(n, n, seed, doubles=doubles)

    assert sum(row.count(DOUBLE) for row in puzzle.numbers) == doubles
    assert_is_solution(puzzle, solve_within(solve, puzzle, seconds))


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize(
    ("n", "doubles", "quadruples", "seconds"),
    [(3, 0, 1, 1.0), (3, 1, 1, 1.0), (5, 1, 2, 1.0), (7, 3, 3, 2.0), (8, 2, 4, 3.0)],
)
def test_solves_random_boards_with_x4_tiles_small_and_large_quickly(n, doubles, quadruples, seconds, seed):
    # sumbreak10 has one x4 tile on 3x3. These take at most 0.91 s; with 4
    # x2 and 4 x4 tiles on 8x8, seed 5 takes 1.9 s, too close to the limit.
    puzzle = random_puzzle(n, n, seed, doubles=doubles, quadruples=quadruples)

    assert sum(row.count(QUADRUPLE) for row in puzzle.numbers) == quadruples
    assert sum(row.count(DOUBLE) for row in puzzle.numbers) == doubles
    assert_is_solution(puzzle, solve_within(solve, puzzle, seconds))


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize(
    ("n", "pluses", "doubles", "quadruples", "seconds"),
    [(3, 2, 0, 0, 1.0), (4, 2, 1, 0, 1.0), (5, 3, 0, 0, 1.0), (6, 4, 1, 1, 1.0), (7, 6, 0, 0, 2.0), (8, 6, 2, 2, 3.0)],
)
def test_solves_random_boards_with_plus2_tiles_small_and_large_quickly(n, pluses, doubles, quadruples, seconds, seed):
    # sumbreak11 has 2 on 3x3. With a +2 tile on the board, numbers need not
    # be the smallest one doubled, and the solver does without the check
    # that counts on it.
    puzzle = random_puzzle(n, n, seed, doubles=doubles, quadruples=quadruples, pluses=pluses)

    assert sum(row.count(PLUS_TWO) for row in puzzle.numbers) == pluses
    assert_is_solution(puzzle, solve_within(solve, puzzle, seconds))


@pytest.mark.parametrize("seed", range(10))
def test_solves_boards_with_numbers_as_spread_out_as_sumbreak1s(seed):
    puzzle = random_puzzle(6, 6, seed, spread=3)

    assert_is_solution(puzzle, solve_within(solve, puzzle, seconds=1.0))
