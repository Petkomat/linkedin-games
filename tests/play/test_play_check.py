"""Seam: the live check on local pages instead of LinkedIn. It reads and solves
the board, saves what it saw, and plays nothing."""

import pytest

from engines.play.games import GAMES
from engines.play.verdict import NOT_READ, SENT_AWAY
from tests.helpers import example

from .pages import hub_html, local_site, page_file, page_showing

pytest.importorskip("playwright.sync_api", reason="needs: uv sync --extra browser")

from engines.play.check import check_all, check_game  # noqa: E402


def test_a_board_that_reads_and_solves_passes_and_its_solution_is_saved(browser, tmp_path):
    page = page_showing(browser, example("sudoku", "sudoku1.png"))

    assert check_game(page, GAMES["sudoku"], tmp_path, start_wait=0, board_wait=5)
    assert (tmp_path / "sudoku.png").exists()
    assert "1 2 3 | 4 5 6" in (tmp_path / "sudoku.md").read_text(encoding="utf-8")
    assert page.evaluate("events") == [], "nothing was played"


def test_a_start_screen_is_clicked_away_first(browser, tmp_path):
    page = page_showing(browser, example("queens", "queens1.png"), behind_start_screen=True)

    assert check_game(page, GAMES["queens"], tmp_path, start_wait=5, board_wait=5)


def test_an_intro_and_then_a_start_screen_are_both_clicked_away(browser, tmp_path):
    # Mini Sudoku showed guests an intro ("Solve now") on GitHub's machines.
    page = page_showing(browser, example("sudoku", "sudoku1.png"), behind_start_screen=True, behind_intro=True)

    assert check_game(page, GAMES["sudoku"], tmp_path, start_wait=5, board_wait=5)


def test_a_start_screen_that_shows_up_late_is_still_clicked_away(browser, tmp_path):
    # GitHub's machines are slow: the screen may come after the first look for it.
    page = page_showing(browser, example("queens", "queens1.png"), behind_start_screen=True, screens_after_ms=2500)

    assert check_game(page, GAMES["queens"], tmp_path, start_wait=1, board_wait=8)


def test_the_board_is_read_as_soon_as_a_late_start_screen_is_gone(browser, tmp_path):
    # A screen halfway through the wait leaves 4 s, plenty to read the board
    # twice, as long as no time goes on looking for more start screens.
    page = page_showing(browser, example("queens", "queens1.png"), behind_start_screen=True, screens_after_ms=4000)

    assert check_game(page, GAMES["queens"], tmp_path, start_wait=1, board_wait=8)


def test_a_start_screen_inside_an_iframe_is_clicked_away(browser, tmp_path):
    # LinkedIn runs Mini Sudoku, intro included, in an iframe.
    page = page_showing(
        browser, example("sudoku", "sudoku1.png"), behind_start_screen=True, behind_intro=True, in_iframe=True
    )

    assert check_game(page, GAMES["sudoku"], tmp_path, start_wait=5, board_wait=8)


def test_a_page_without_a_board_fails_and_keeps_a_screenshot_of_what_it_saw(browser, tmp_path):
    page = browser.new_page()
    page.set_content("<p>Sign in to play</p>")

    assert not check_game(page, GAMES["zip"], tmp_path, start_wait=0, board_wait=2)
    assert (tmp_path / "zip.png").exists()
    assert not (tmp_path / "zip.md").exists()


def test_every_game_is_checked_on_its_own_page_and_reported_by_name(browser, tmp_path):
    # What the Watcher runs every day: one verdict per game.
    blank = tmp_path / "blank.html"
    blank.write_text("<p>Sign in to play</p>", encoding="utf-8")
    urls = {
        "queens": page_file(tmp_path, example("queens", "queens1.png"), behind_start_screen=True),
        "sudoku": page_file(tmp_path, example("sudoku", "sudoku1.png")),
        "zip": blank.as_uri(),
    }

    verdicts = check_all(["queens", "sudoku", "zip"], tmp_path / "out", browser, urls, start_wait=1, board_wait=5)

    assert {name: verdict.solved for name, verdict in verdicts.items()} == {"queens": True, "sudoku": True, "zip": False}
    assert verdicts["queens"].reason is None
    assert verdicts["zip"].final_url == blank.as_uri(), "it stayed on the game's page"
    assert verdicts["zip"].reason == NOT_READ
    assert (tmp_path / "out" / "zip.png").exists(), "what the failed check saw"


def test_a_game_whose_page_sends_the_guest_elsewhere_is_sent_away_and_says_where_it_ended(browser, tmp_path):
    # Run 48156737119: LinkedIn sent the guest from /games/zip/ to the games hub,
    # and the check waited there for a board that never came.
    pages = {"/games/zip/": "<script>location.replace('/games/')</script>", "/games/": hub_html(("Zip", "/games/zip/", False))}
    with local_site(lambda path: (pages.get(path, ""), "text/html")) as (site, _):
        verdicts = check_all(["zip"], tmp_path, browser, {"zip": f"{site}games/zip/"}, start_wait=0, board_wait=2)

    zip_ = verdicts["zip"]
    assert not zip_.solved
    assert zip_.url == f"{site}games/zip/"
    assert zip_.final_url == f"{site}games/"
    assert zip_.reason == SENT_AWAY
    assert (tmp_path / "zip.png").exists(), "what the failed check saw"
