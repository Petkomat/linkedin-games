"""The Watcher: turns the daily guest check, CI on main and a silent team
into incidents, one open incident per problem."""

from __future__ import annotations

from datetime import timedelta

from engines.play.verdict import NOT_READ, SENT_AWAY, Verdict
from team.watcher import watch

from .fakes import T0, FakeGitHub

TITLES = {"queens": "Queens", "zip": "Zip", "tango": "Tango"}
RUN = "https://github.com/owner/linkedin-games/actions/runs/42"
HUB = "https://www.linkedin.com/games/"
ZIP = "https://www.linkedin.com/games/zip/"


def checked(**solved: bool) -> dict[str, Verdict]:
    """The daily check's verdicts on games that stayed on their own pages:
    True if today's board read and solved."""
    return {game: Verdict(f"{HUB}{game}/", f"{HUB}{game}/", ok) for game, ok in solved.items()}


def incidents(github: FakeGitHub):
    return [issue for issue in github.open_issues() if "kind:incident" in issue.labels]


def test_a_game_that_fails_today_is_an_incident_with_the_run_that_saw_it():
    github = FakeGitHub()

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert "Zip" in incident.title
    assert RUN in incident.body
    assert incident.author == "github-actions[bot]"


def test_boards_that_read_and_solve_are_no_incident():
    github = FakeGitHub()

    watch(github, checked(queens=True, zip=True, tango=True), TITLES, RUN, T0)

    assert incidents(github) == []


def test_a_board_that_fails_on_the_games_own_page_names_the_page_and_why():
    github = FakeGitHub()

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert ZIP in incident.body
    assert NOT_READ in incident.body
    assert SENT_AWAY not in incident.body


def test_a_game_that_linkedin_sent_elsewhere_names_both_pages_and_says_the_engine_may_be_fine():
    # Run 48156737119: LinkedIn sent the guest from Zip's page to the games hub,
    # and a Developer was sent to fix a Zip engine that had nothing wrong with it.
    github = FakeGitHub()

    watch(github, {**checked(queens=True, tango=True), "zip": Verdict(ZIP, HUB, solved=False)}, TITLES, RUN, T0)

    [incident] = incidents(github)
    assert SENT_AWAY in incident.body
    assert f"from {ZIP} to {HUB}" in incident.body
    assert "engine may be fine" in incident.body
    assert NOT_READ not in incident.body


def test_the_same_failure_the_next_day_is_a_comment_not_a_new_incident():
    github = FakeGitHub()
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN + "3", T0 + timedelta(days=1))

    [incident] = incidents(github)
    assert RUN + "3" in github.comments_on(incident.number)[-1].body


def test_seen_again_says_where_the_page_was_and_why_it_failed_that_day():
    github = FakeGitHub()
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    sent_away = {**checked(queens=True, tango=True), "zip": Verdict(ZIP, HUB, solved=False)}
    watch(github, sent_away, TITLES, RUN + "3", T0 + timedelta(days=1))

    [incident] = incidents(github)
    again = github.comments_on(incident.number)[-1].body
    assert SENT_AWAY in again
    assert f"from {ZIP} to {HUB}" in again


def test_every_game_failing_at_once_is_one_blocked_incident():
    github = FakeGitHub()

    watch(github, checked(queens=False, zip=False, tango=False), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert "block" in incident.title.lower()


def test_red_tests_on_main_are_an_incident():
    github = FakeGitHub()

    watch(github, checked(queens=True), TITLES, RUN, T0, ci_failed=True)

    [incident] = incidents(github)
    assert "tests" in incident.title.lower()


def test_a_team_that_has_not_touched_its_tasks_for_a_day_is_an_incident():
    github = FakeGitHub()
    github.open_issue("Zip misreads", labels=("stage:develop",), age=timedelta(hours=30))
    github.open_issue("Waits for the owner", labels=("stage:ready",), age=timedelta(days=3))

    watch(github, checked(queens=True), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert "#1" in incident.body


def test_a_waiting_owner_or_a_busy_team_is_no_incident():
    github = FakeGitHub()
    github.open_issue("Waits for the owner", labels=("stage:develop", "needs-human"), age=timedelta(days=3))
    github.open_issue("Being worked on", labels=("stage:review",), age=timedelta(hours=2))
    github.open_issue("Part 3 of a split task", labels=("stage:develop", "blocked"), age=timedelta(days=3))

    watch(github, checked(queens=True, zip=True), TITLES, RUN, T0)

    assert incidents(github) == []
