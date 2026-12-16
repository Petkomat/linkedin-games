"""The Watcher: turns the daily guest check, CI on main and a silent team
into incidents, one open incident per problem."""

from __future__ import annotations

import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from engines.play.verdict import NOT_READ, SENT_AWAY, Verdict
from team.watcher import VERDICTS, keep_verdicts, watch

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


def test_the_same_failure_the_next_day_is_a_comment_not_a_new_incident():
    github = FakeGitHub()
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN + "3", T0 + timedelta(days=1))

    [incident] = incidents(github)
    assert RUN + "3" in github.comments_on(incident.number)[-1].body


def test_seen_again_says_where_the_page_was_and_why_it_failed_that_day():
    github = FakeGitHub()
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, T0)

    deeper = {**checked(queens=True, tango=True), "zip": Verdict(ZIP, f"{ZIP}results/", solved=False)}
    watch(github, deeper, TITLES, RUN + "3", T0 + timedelta(days=1))

    [incident] = incidents(github)
    again = github.comments_on(incident.number)[-1].body
    assert NOT_READ in again
    assert f"{ZIP}results/" in again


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


SHA ="bff4fd4a1c9e7f02b6d35c8e9a4f1d2b3c4e5f60"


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


# A redirect: LinkedIn sends the guest from a game's page to the games hub now
# and then (9 of 42 checks in six runs), so only one that lasts is reported.


def redirected(*games: str) -> dict[str, Verdict]:
    """Today's verdicts: these games were sent to the hub, the other games of TITLES read."""
    return {**checked(**{game: True for game in TITLES}), **{game: Verdict(f"{HUB}{game}/", HUB, solved=False) for game in games}}


def ran(github: FakeGitHub, run: str, when: datetime, results: dict[str, Verdict] | None, started: datetime | None = None) -> None:
    """An earlier daily run that checked at `when` and kept `results`, None if
    it left no verdicts."""
    text = None
    if results is not None:
        with tempfile.TemporaryDirectory() as folder:
            keep_verdicts(results, Path(folder), when)
            text = (Path(folder) / VERDICTS).read_text(encoding="utf-8")
    github.daily[run] = (started or when, text)


def days_ago(days: int) -> datetime:
    return T0 - timedelta(days=days)


def sent_away_incidents(github: FakeGitHub):
    return [issue for issue in incidents(github) if issue.title == "LinkedIn sends the guest away"]


def test_one_redirect_files_nothing():
    github = FakeGitHub()

    assert watch(github, redirected("zip"), TITLES, RUN, T0) == []
    assert incidents(github) == []


def test_one_redirect_adds_nothing_to_an_open_incident_of_that_game():
    github = FakeGitHub()
    watch(github, checked(queens=True, zip=False, tango=True), TITLES, RUN, days_ago(1))
    [incident] = incidents(github)

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == [incident]
    assert github.comments_on(incident.number) == []


def test_sent_away_on_two_runs_in_a_row_files_nothing():
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected())
    ran(github, "41", days_ago(1), redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == []


def test_sent_away_on_three_runs_in_a_row_is_the_shared_incident():
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip"))
    ran(github, "41", days_ago(1), redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert incident.title == "LinkedIn sends the guest away"
    assert '<!-- watch {"watch": "sent-away"} -->' in incident.body
    assert f"Zip: from {ZIP} to {HUB}" in incident.body
    assert "engine may be fine" in incident.body
    assert RUN in incident.body
    assert "Queens" not in incident.body


def test_the_shared_incident_names_the_commit_the_run_tested():
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip"))
    ran(github, "41", days_ago(1), redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN, T0, commit=SHA)

    [incident] = sent_away_incidents(github)
    assert SHA in incident.body


def test_the_shared_incident_names_every_game_with_a_streak_and_no_other():
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip", "queens"))
    ran(github, "41", days_ago(1), redirected("zip", "queens"))

    today = {**redirected("zip", "queens", "tango"), **checked(wend=True)}  # Tango for the first time
    watch(github, today, {**TITLES, "wend": "Wend"}, RUN, T0)

    [incident] = incidents(github)
    assert "Zip" in incident.body and "Queens" in incident.body
    assert "Tango" not in incident.body


def test_a_streak_the_next_day_is_seen_again_naming_that_day_s_games():
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip", "queens"))
    ran(github, "41", days_ago(1), redirected("zip", "queens"))
    watch(github, redirected("zip"), TITLES, RUN, T0)
    ran(github, "42", T0, redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN + "3", T0 + timedelta(days=1))

    [incident] = sent_away_incidents(github)
    again = github.comments_on(incident.number)[-1].body
    assert RUN + "3" in again
    assert f"Zip: from {ZIP} to {HUB}" in again
    assert "Queens" not in again


def test_a_run_that_read_the_game_breaks_the_streak():
    github = FakeGitHub()
    ran(github, "39", days_ago(3), redirected("zip"))
    ran(github, "40", days_ago(2), redirected())
    ran(github, "41", days_ago(1), redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == []


def test_the_current_run_is_not_one_of_the_earlier_runs():
    github = FakeGitHub()
    ran(github, "41", days_ago(2), redirected("zip"))
    ran(github, "42", days_ago(1), redirected("zip"))  # RUN's own id, as a re-run has

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == []


def test_two_runs_on_the_same_day_are_not_two_of_the_three():
    today = FakeGitHub()
    ran(today, "40", days_ago(1), redirected("zip"))
    ran(today, "41", T0 - timedelta(hours=3), redirected("zip"))  # one started by hand
    yesterday = FakeGitHub()
    ran(yesterday, "40", days_ago(1) - timedelta(hours=3), redirected("zip"))
    ran(yesterday, "41", days_ago(1), redirected("zip"))

    watch(today, redirected("zip"), TITLES, RUN, T0)
    watch(yesterday, redirected("zip"), TITLES, RUN, T0)

    assert incidents(today) == []
    assert incidents(yesterday) == []


def test_a_day_on_which_one_of_its_runs_read_the_game_is_not_sent_away():
    github = FakeGitHub()
    ran(github, "39", days_ago(2), redirected("zip"))
    ran(github, "40", days_ago(1) - timedelta(hours=3), redirected())
    ran(github, "41", days_ago(1), redirected("zip"))

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == []


def test_a_run_s_day_is_the_day_it_checked_not_the_day_it_started():
    # A run may start just before midnight and check after it.
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip"))
    ran(github, "41", days_ago(1), redirected("zip"), started=days_ago(2).replace(hour=23))

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert len(sent_away_incidents(github)) == 1


def test_an_earlier_run_with_no_verdict_for_the_game_does_not_count():
    no_file = FakeGitHub()  # it died, the hub blocked it, or it ran older code
    ran(no_file, "39", days_ago(3), redirected("zip"))
    ran(no_file, "40", days_ago(2), redirected("zip"))
    ran(no_file, "41", days_ago(1), None)
    no_game = FakeGitHub()
    ran(no_game, "40", days_ago(2), redirected("zip"))
    ran(no_game, "41", days_ago(1), checked(queens=True))

    watch(no_file, redirected("zip"), TITLES, RUN, T0)
    watch(no_game, redirected("zip"), TITLES, RUN, T0)

    assert incidents(no_file) == []
    assert incidents(no_game) == []


def test_a_run_whose_artifact_does_not_download_does_not_count(capsys):
    github = FakeGitHub()
    ran(github, "40", days_ago(2), redirected("zip"))
    ran(github, "41", days_ago(1), redirected("zip"))
    github.download_errors.add("41")

    watch(github, redirected("zip"), TITLES, RUN, T0)

    assert incidents(github) == []
    assert "41" in capsys.readouterr().out


def test_history_that_cannot_be_read_still_files_the_other_incidents_and_says_so(capsys):
    github = FakeGitHub()
    github.history_error = RuntimeError("gh run list: HTTP 502")
    github.open_issue("Zip misreads", labels=("stage:develop",), age=timedelta(hours=30))
    results = {**redirected("zip"), "queens": Verdict(f"{HUB}queens/", f"{HUB}queens/", solved=False)}

    opened = watch(github, results, TITLES, RUN, T0, ci_failed=True)

    assert len(opened) == 3  # Queens, the tests and the team
    assert sent_away_incidents(github) == []
    assert "HTTP 502" in capsys.readouterr().out


def test_every_game_sent_away_in_one_run_is_still_a_blocked_incident():
    github = FakeGitHub()

    watch(github, redirected("queens", "zip", "tango"), TITLES, RUN, T0)

    [incident] = incidents(github)
    assert "block" in incident.title.lower()
