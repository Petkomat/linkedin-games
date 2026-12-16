"""The daily guest run's view of what is built: the slugs of the registered
games, which the Scout leaves out of the hub's new games."""

from __future__ import annotations

import json
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from engines.play.games import GAMES
from engines.play.verdict import SENT_AWAY, Verdict

pytest.importorskip("playwright.sync_api", reason="needs: uv sync --extra browser")

from team import daily  # noqa: E402
from team.daily import built_slugs  # noqa: E402

from .fakes import FakeGitHub  # noqa: E402

HUB = "https://www.linkedin.com/games/"


def test_the_built_slugs_are_the_registered_games_slugs():
    assert built_slugs() == {game.slug for game in GAMES.values()}
    assert built_slugs() == {"patches", "queens", "mini-sudoku", "sumbreak", "tango", "wend", "zip"}


def test_each_game_is_at_its_slug_on_the_hub():
    for game in GAMES.values():
        assert game.url == f"{HUB}{game.slug}/"
    assert GAMES["sudoku"].url == "https://www.linkedin.com/games/mini-sudoku/"


def test_the_run_keeps_each_game_s_verdict_in_its_artifact(tmp_path, monkeypatch):
    # A later run reads it to see whether a redirect lasts. Nothing here visits LinkedIn.
    page = SimpleNamespace(goto=lambda url: SimpleNamespace(status=200), content=lambda: "", screenshot=lambda **_: None, close=lambda: None)
    browser = SimpleNamespace(new_page=lambda **_: page, close=lambda: None)
    playwright = SimpleNamespace(chromium=SimpleNamespace(launch=lambda **_: browser))
    verdicts = {"queens": Verdict(f"{HUB}queens/", HUB, solved=False), "zip": Verdict(f"{HUB}zip/", f"{HUB}zip/", solved=True)}
    github = FakeGitHub()
    github.main_ci_failed = lambda: False
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/linkedin-games")
    monkeypatch.setattr(daily, "sync_playwright", lambda: nullcontext(playwright))
    monkeypatch.setattr(daily, "GhGitHub", lambda repo, run: github)
    monkeypatch.setattr(daily, "scout", lambda *args: [])
    monkeypatch.setattr(daily, "check_all", lambda *args: verdicts)

    assert daily.main(["--out", str(tmp_path)]) == 0

    kept = json.loads((tmp_path / "verdicts.json").read_text(encoding="utf-8"))
    assert kept["games"] == {"queens": SENT_AWAY, "zip": None}
