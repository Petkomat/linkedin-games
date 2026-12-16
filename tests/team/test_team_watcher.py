"""The Watcher: turns the daily guest check, CI on main and a silent team
into incidents, one open incident per problem."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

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


SHA = "bff4fd4a1c9e7f02b6d35c8e9a4f1d2b3c4e5f60"


def closed_incident(github: FakeGitHub, game: str, when: datetime) -> int:
    """An incident for `game`, filed a day before `when` and closed then."""
    github.now = when - timedelta(days=1)
    [number] = watch(github, {**checked(queens=True, tango=True), **checked(**{game: False})}, TITLES, RUN, github.now)
    github.now = when
    github.close(number)
    return number


def test_a_game_fixed_while_the_run_was_going_is_not_filed_again_and_the_log_says_why(capsys):
    # Run 48432094413 tested code from before PR #60 merged and closed #57, then
    # filed #68 for the engine that main had already fixed.
    github = FakeGitHub()
    number = closed_incident(github, "zip", T0 + timedelta(minutes=23))

    opened = watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0 + timedelta(hours=1), started=T0)

    assert opened == []
    assert incidents(github) == []
    assert github.comments_on(number) == []
    log = capsys.readouterr().out
    assert "skipped Zip" in log
    assert f"#{number}" in log


def test_a_game_whose_last_incident_was_closed_before_the_run_is_filed():
    github = FakeGitHub()
    closed_incident(github, "zip", T0 - timedelta(minutes=1))

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0 + timedelta(hours=1), started=T0)

    [incident] = incidents(github)
    assert "Zip" in incident.title


def test_another_games_incident_closed_during_the_run_holds_nothing_back():
    github = FakeGitHub()
    closed_incident(github, "tango", T0 + timedelta(minutes=23))

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0 + timedelta(hours=1), started=T0)

    [incident] = incidents(github)
    assert "Zip" in incident.title


def test_an_open_incident_is_seen_again_even_if_an_earlier_one_closed_during_the_run():
    github = FakeGitHub()
    closed_incident(github, "zip", T0 + timedelta(minutes=23))
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)
    [incident] = incidents(github)

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN + "3", T0 + timedelta(hours=1), started=T0)

    assert incidents(github) == [incident]
    assert RUN + "3" in github.comments_on(incident.number)[-1].body


def test_every_game_failing_is_still_blocked_when_an_incident_closed_during_the_run():
    github = FakeGitHub()
    closed_incident(github, "zip", T0 + timedelta(minutes=23))

    watch(github, checked(queens=False, zip=False, tango=False), TITLES, RUN, T0 + timedelta(hours=1), started=T0)

    [incident] = incidents(github)
    assert "block" in incident.title.lower()


@pytest.mark.parametrize(
    ("solved", "ci_failed"),
    [
        ({"queens": True, "zip": False}, False),  # a game
        ({"queens": False, "zip": False}, False),  # blocked
        ({"queens": True}, True),  # ci
    ],
)
def test_every_incident_names_the_commit_the_run_tested(solved: dict[str, bool], ci_failed: bool):
    github = FakeGitHub()

    watch(github, checked(**solved), TITLES, RUN, T0, ci_failed=ci_failed, commit=SHA)

    [incident] = incidents(github)
    assert SHA in incident.body


def test_the_silent_team_incident_names_the_commit_and_keeps_its_marker():
    github = FakeGitHub()
    github.open_issue("Zip misreads", labels=("stage:develop",), age=timedelta(hours=30))
    watch(github, checked(queens=True), TITLES, RUN, T0, commit=SHA)

    watch(github, checked(queens=True), TITLES, RUN + "3", T0, commit=SHA)

    [incident] = incidents(github)
    assert SHA in incident.body
    assert len(github.comments_on(incident.number)) == 1


def test_a_run_that_knows_no_commit_names_none():
    github = FakeGitHub()

    watch(github, checked(queens=True, zip=False), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert "commit" not in incident.body
