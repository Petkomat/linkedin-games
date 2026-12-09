import pytest
from PIL import Image

from engines.zip import read_puzzle
from tests.helpers import example

from .boards import ZIP1, ZIP2, ZIP3, ZIP4


def test_reads_the_numbers():
    # zip1.png has the start of a path drawn over the 1, and the pointer on it.
    assert read_puzzle(example("zip", "zip1.png")) == ZIP1


def test_reads_the_walls():
    # zip2.jpg is a blurry video frame with half the path drawn, and buttons
    # below the board one row's height apart.
    assert read_puzzle(example("zip", "zip2.jpg")) == ZIP2


def test_reads_two_digit_numbers_and_thin_digits():
    # zip3.png's 3 is thin: it matches Pillow's 3 only 0.572, less than
    # any digit on the other example boards.
    assert read_puzzle(example("zip", "zip3.png")) == ZIP3


@pytest.mark.parametrize("scale", [1, 2])  # 2: a high-resolution screen
def test_reads_the_board_the_guest_check_saw_after_being_sent_to_the_hub(scale):
    # On 2026-12-08 LinkedIn sent the daily check's guest from Zip's page to
    # the games hub, so it saw no board (issue #59). zip4.png is the board the
    # same check read the next time, on 2026-12-10.
    page = Image.open(example("zip", "zip4.png"))
    page = page.resize((scale * page.width, scale * page.height), Image.LANCZOS)

    assert read_puzzle(page) == ZIP4
