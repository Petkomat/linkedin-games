"""Seam: the guest tools the agent team uses, on local pages instead of LinkedIn.

`shot` saves what a game's page shows a guest (for boards of a game that isn't
built yet); `play` reads, solves and plays a built game as a guest, and keeps
a video, the final board and the solution for the PR.
"""

from __future__ import annotations

import subprocess
import sys

import pytest
from PIL import Image

from engines.play.games import GAMES
from engines.play.motion import INSTANT
from engines.play.result import ResultWait
from engines.play.timing import INSTANT as NO_WAITING
from engines.play.verdict import NOT_READ, SENT_AWAY, Verdict
from tests.helpers import example

from .pages import SCALE, hub_html, local_site, page_file, page_showing, showing
from .test_play_in_browser import gestures, one_by_one, presses, same_gestures

pytest.importorskip("playwright.sync_api", reason="needs: uv sync --extra browser")

from engines.play.browser import Player  # noqa: E402
from engines.play.guest import game_url, play, recorded_page, run, shot, told  # noqa: E402


def test_a_slug_is_a_linkedin_game_page_and_a_url_stays_as_it_is():
    assert game_url("sumbreak") == "https://www.linkedin.com/games/sumbreak/"
    assert game_url("file:///C:/pages/queens.html") == "file:///C:/pages/queens.html"


def test_a_shot_clicks_the_start_screen_away_and_saves_the_board(browser, tmp_path):
    page = page_showing(browser, example("queens", "queens1.png"), behind_start_screen=True)

    shot(page, tmp_path / "queens.png", start_wait=5, settle=0.5)

    queens = GAMES["queens"]
    saved = queens.scan(Image.open(tmp_path / "queens.png"))
    assert saved.puzzle == queens.scan(example("queens", "queens1.png")).puzzle


def test_the_shot_command_opens_any_page_in_a_fresh_browser(tmp_path):
    # A new game isn't in the registry yet; the command takes its page as it is.
    url = page_file(tmp_path, example("tango", "tango1.png"), behind_start_screen=True)

    done = subprocess.run(
        [sys.executable, "-m", "engines.play.guest", "shot", url, "--out", str(tmp_path / "new" / "board.png")],
        capture_output=True, text=True, timeout=120, check=False,
    )

    assert done.returncode == 0, done.stderr
    tango = GAMES["tango"]
    saved = tango.scan(Image.open(tmp_path / "new" / "board.png"))
    assert saved.puzzle == tango.scan(example("tango", "tango1.png")).puzzle


def test_a_guest_play_enters_the_moves_and_keeps_a_video_the_final_board_and_the_solution(browser, tmp_path):
    queens = GAMES["queens"]
    original = queens.scan(example("queens", "queens1.png"))
    url = page_file(tmp_path, example("queens", "queens1.png"), scale=SCALE, behind_start_screen=True)
    _, viewport = showing(example("queens", "queens1.png"))  # the board fills the window, as on LinkedIn
    out = tmp_path / "out"

    with recorded_page(browser, out / "queens.webm", device_scale_factor=SCALE, viewport=viewport) as page:
        verdict = play(page, queens, out, url, Player(page, tempo=NO_WAITING, hand=INSTANT), start_wait=5, board_wait=8)
        recorded = gestures(page.evaluate("events"), original.grid)

    assert verdict.solved
    assert verdict.reason is None
    _start_click, *moves = recorded  # "Start game" lies over the board's first row
    assert same_gestures(moves, one_by_one(queens.moves(original.puzzle)))
    assert "Q" in (out / "queens.md").read_text(encoding="utf-8")
    assert Image.open(out / "queens.png").size[0] > 0
    assert (out / "queens.webm").stat().st_size > 0


def play_queens1(browser, out, result_wait: ResultWait, **ending) -> Verdict:
    """A guest play of queens1.png behind a start screen, on a page that ends
    as `ending` says (see pages.page_showing). The board fills the window, as
    LinkedIn's board fills the middle of its page."""
    queens = GAMES["queens"]
    _, viewport = showing(example("queens", "queens1.png"))
    url = page_file(out.parent, example("queens", "queens1.png"), scale=SCALE, behind_start_screen=True, **ending)
    with recorded_page(browser, out / "queens.webm", device_scale_factor=SCALE, viewport=viewport) as page:
        player = Player(page, tempo=NO_WAITING, hand=INSTANT, result_wait=result_wait)
        return play(page, queens, out, url, player, start_wait=5, board_wait=8)


def test_a_guest_play_waits_out_a_blank_page_after_the_last_move_and_saves_what_shows_next(browser, tmp_path):
    # Zip and Wend went blank for more than 2 s on their way to the result screen.
    out = tmp_path / "out"
    wait = ResultWait(first_look=0.5, limit=10, poll=0.2, settle=0.2)

    verdict = play_queens1(browser, out, wait, blank_after_moves=presses("queens", "queens1.png"), back_after_ms=2500)

    assert verdict.solved
    queens = GAMES["queens"]
    saved = queens.scan(Image.open(out / "queens.png"))
    assert saved.puzzle == queens.scan(example("queens", "queens1.png")).puzzle


def test_a_guest_play_whose_page_stays_blank_still_counts_and_keeps_the_last_screenshot(browser, tmp_path):
    out = tmp_path / "out"
    wait = ResultWait(first_look=0.2, limit=1, poll=0.2, settle=0)

    verdict = play_queens1(browser, out, wait, blank_after_moves=presses("queens", "queens1.png"))

    assert verdict.solved
    assert (out / "queens.png").exists()


def test_a_guest_play_without_a_board_on_the_games_page_plays_nothing_says_so_and_keeps_what_it_saw(
    browser, tmp_path, capsys
):
    blank = tmp_path / "blank.html"
    blank.write_text("<p>Sign in to play</p>", encoding="utf-8")
    out = tmp_path / "out"

    code = run(browser, GAMES["zip"], out, blank.as_uri(), start_wait=0, board_wait=2)

    assert code == 1
    printed = capsys.readouterr().out.splitlines()
    assert printed[-1] == f"Not played: {NOT_READ}; opened {blank.as_uri()}, ended at {blank.as_uri()}; see {out}"
    assert (out / "zip.png").exists()
    assert not (out / "zip.md").exists()


def test_a_played_game_says_played_and_where_the_files_are(tmp_path):
    queens = GAMES["queens"].url

    assert told(Verdict(queens, queens, solved=True), tmp_path / "out") == f"Played; see {tmp_path / 'out'}"


def test_a_guest_play_sent_away_from_the_games_page_says_so_and_where_the_page_ended(browser, tmp_path, capsys):
    # 2026-12-10: LinkedIn sent the guest from /games/sumbreak/ to the games
    # hub, and guest play said only "No solvable board".
    pages = {
        "/games/sumbreak/": "<script>location.replace('/games/')</script>",
        "/games/": hub_html(("Sumbreak", "/games/sumbreak/", False)),
    }
    out = tmp_path / "out"

    with local_site(lambda path: (pages.get(path, ""), "text/html")) as (site, _):
        code = run(browser, GAMES["sumbreak"], out, f"{site}games/sumbreak/", start_wait=0, board_wait=2)

    assert code == 1
    printed = capsys.readouterr().out.splitlines()
    assert printed[-1] == f"Not played: {SENT_AWAY}; opened {site}games/sumbreak/, ended at {site}games/; see {out}"
    assert (out / "sumbreak.png").exists(), "what the failed play saw"
