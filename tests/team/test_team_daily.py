"""The daily guest run: the slugs of the registered games, which the Scout
leaves out of the hub's new games, and what the run tells the Watcher about
itself."""

from __future__ import annotations

from datetime import timedelta

import pytest

from engines.play.games import GAMES
from engines.play.verdict import Verdict

pytest.importorskip("playwright.sync_api", reason="needs: uv sync --extra browser")

from team import daily  # noqa: E402
from team.daily import built_slugs  # noqa: E402

from .fakes import T0, FakeGitHub  # noqa: E402

HUB = "https://www.linkedin.com/games/"


def test_the_built_slugs_are_the_registered_games_slugs():
    assert built_slugs() == {game.slug for game in GAMES.values()}
    assert built_slugs() == {"patches", "queens", "mini-sudoku", "sumbreak", "tango", "wend", "zip"}


def test_each_game_is_at_its_slug_on_the_hub():
    for game in GAMES.values():
        assert game.url == f"{HUB}{game.slug}/"
    assert GAMES["sudoku"].url == "https://www.linkedin.com/games/mini-sudoku/"


class Hub:
    """Stands in for Playwright, the browser and the games hub's page, which
    answers with `status`."""

    def __init__(self, status: int) -> None:
        self.status = status
        self.chromium = self

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return None

    def launch(self, **options):
        return self

    def new_page(self, **options):
        return self

    def goto(self, url):
        return self

    def content(self):
        return "<html></html>"

    def screenshot(self, **options):
        return None

    def close(self):
        return None


def run_daily(monkeypatch, tmp_path, github: FakeGitHub, status: int = 200) -> None:
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/linkedin-games")
    monkeypatch.setattr(daily, "GhGitHub", lambda repo, run: github)
    monkeypatch.setattr(daily, "sync_playwright", lambda: Hub(status))
    assert daily.main(["--out", str(tmp_path)]) == 0


def zip_fails_after_its_incident_was_closed(monkeypatch, github: FakeGitHub) -> None:
    """The Scout finds nothing, Zip no longer reads, and its last incident is closed."""
    number = github.open_issue("Zip", labels=("kind:incident",), body='<!-- watch {"watch": "game:zip"} -->')
    github.close(number)
    page = "https://www.linkedin.com/games/zip/"
    results = {"queens": Verdict(page, page, solved=True), "zip": Verdict(page, page, solved=False)}
    monkeypatch.setattr(daily, "scout", lambda *args, **options: [])
    monkeypatch.setattr(daily, "check_all", lambda *args: results)
    monkeypatch.setattr(github, "main_ci_failed", lambda: False, raising=False)


def test_a_blocked_hub_is_an_incident_that_names_the_commit(monkeypatch, tmp_path):
    github = FakeGitHub()
    monkeypatch.setenv("GITHUB_SHA", "bff4fd4")

    run_daily(monkeypatch, tmp_path, github, status=999)

    [incident] = github.open_issues()
    assert "bff4fd4" in incident.body


def test_the_run_skips_a_game_fixed_since_it_was_created(monkeypatch, tmp_path):
    github = FakeGitHub()
    zip_fails_after_its_incident_was_closed(monkeypatch, github)
    monkeypatch.setenv("GITHUB_RUN_ID", "42")
    created = {"42": T0 - timedelta(hours=1)}
    monkeypatch.setattr(github, "run_started", created.__getitem__, raising=False)

    run_daily(monkeypatch, tmp_path, github)

    assert github.open_issues() == []


def test_a_local_run_names_no_commit_and_skips_nothing(monkeypatch, tmp_path):
    github = FakeGitHub()
    zip_fails_after_its_incident_was_closed(monkeypatch, github)
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)

    run_daily(monkeypatch, tmp_path, github)

    [incident] = github.open_issues()
    assert "commit" not in incident.body
