"""The Watcher: turns problems into incidents. It watches the daily guest
check of every built game, the tests on main, and the team itself (tasks
nobody has touched for a day: the owner's machine is off, or the
orchestrator died). One problem keeps one open incident; seeing it again
adds a comment. An incident names the commit the run tested, and a game's
incident closed after the run started is not filed again: the run tested code
from before the fix.

LinkedIn now and then sends a guest from a game's page elsewhere, so a single
redirect files nothing. Only a game sent away on STREAK daily runs in a row is
reported, in one incident for all such games."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Protocol

from engines.play.verdict import SENT_AWAY, Verdict

from .model import BLOCKED, DEVELOP, INCIDENT, NEEDS_HUMAN, OPS, REVIEW, TRIAGE, Issue

MARK = re.compile(r"<!-- watch (\{.*?\}) -->")
AT_WORK = {TRIAGE, DEVELOP, REVIEW, OPS}  # stages where an agent should be busy
SILENCE = timedelta(hours=24)
VERDICTS = "verdicts.json"  # each game's verdict, kept in a daily run's artifact
STREAK = 3  # daily runs in a row, on different days, before a redirect is reported


class GitHub(Protocol):
    def open_issues(self) -> list[Issue]: ...
    def all_issues(self, label: str) -> list[Issue]: ...
    def create_issue(self, title: str, body: str, labels: set[str]) -> int: ...
    def comment(self, number: int, body: str) -> None: ...
    def daily_runs(self) -> list[tuple[str, datetime]]: ...
    def daily_file(self, run_id: str, name: str) -> str | None: ...


def incident(
    github: GitHub, key: str, title: str, body: str, run_url: str, when: datetime | None = None, again: str = "",
    commit: str = "",
) -> int | None:  # fmt: skip
    """Open an incident for `key`, or note on the open one that it happened
    again, with `again` about this time if given. A new incident names
    `commit`, the code the run tested, if known. Returns the new incident's
    number, or None."""
    if issue := _open_incident(github, key):
        seen = f"Seen again on {(when or datetime.now()):%Y-%m-%d}: {run_url}"
        github.comment(issue.number, f"{seen}\n\n{again}" if again else seen)
        return None
    if commit:
        body += f"\n\nThe daily run tested commit {commit}."
    marker = json.dumps({"watch": key})
    return github.create_issue(title, f"{body}\n\n<!-- watch {marker} -->", {INCIDENT})


def _open_incident(github: GitHub, key: str) -> Issue | None:
    return next((issue for issue in github.open_issues() if INCIDENT in issue.labels and _key(issue.body) == key), None)


def _closed_since(github: GitHub, key: str, since: datetime) -> Issue | None:
    """An incident for `key` that was closed after `since`, with none open now."""
    if _open_incident(github, key):
        return None
    return next((i for i in github.all_issues(INCIDENT) if _key(i.body) == key and i.closed and i.closed > since), None)


def keep_verdicts(results: dict[str, Verdict], folder: Path, now: datetime) -> None:
    """Keep each game's verdict in `folder` for later runs: when it was checked,
    and why it failed, None if it didn't."""
    folder.mkdir(parents=True, exist_ok=True)
    kept = {"checked": now.isoformat(), "games": {game: verdict.reason for game, verdict in results.items()}}
    (folder / VERDICTS).write_text(json.dumps(kept), encoding="utf-8", newline="\n")


def _read_verdicts(github: GitHub, run_id: str, started: datetime) -> tuple[date, dict[str, str | None]]:
    """The day an earlier run checked on, and why each game failed then. A run
    that kept no verdicts, or whose verdicts can't be read, has none."""
    try:
        text = github.daily_file(run_id, VERDICTS)
        if text is not None:
            kept = json.loads(text)
            return datetime.fromisoformat(kept["checked"]).date(), dict(kept["games"])
    except Exception as error:  # one run's artifact: it then counts as having no verdicts
        print(f"Watcher: no verdicts from daily run {run_id}: {error}", flush=True)
    return started.date(), {}


def _lasting(github: GitHub, sent: list[str], run_id: str, now: datetime) -> list[str]:
    """Of the games `sent` away today, those also sent away on each of the
    STREAK - 1 days with a daily run before. The runs of one day count once, and
    only if every verdict they have on the game is SENT_AWAY."""
    if not sent:
        return []
    days: dict[date, dict[str, bool]] = {}  # earlier day -> game -> sent away
    for earlier, started in github.daily_runs():  # newest first
        if earlier == run_id:
            continue
        day, reasons = _read_verdicts(github, earlier, started)
        if day >= now.date():
            continue
        if len(days) >= STREAK - 1 and day < min(days):
            break
        games = days.setdefault(day, {})
        for game, reason in reasons.items():
            games[game] = games.get(game, True) and reason == SENT_AWAY
    before = sorted(days, reverse=True)[: STREAK - 1]
    if len(before) < STREAK - 1:
        return []
    return [game for game in sent if all(days[day].get(game) for day in before)]


def _key(body: str) -> str | None:
    found = MARK.search(body)
    return json.loads(found.group(1)).get("watch") if found else None


def watch(
    github: GitHub, results: dict[str, Verdict], titles: dict[str, str], run_url: str, now: datetime, ci_failed: bool = False,
    commit: str = "", started: datetime | None = None,
) -> list[int]:  # fmt: skip
    """File today's incidents. `results` says, per game, whether the guest
    check read and solved today's board, and if not, where the page was and why.
    `run_url` ends in this daily run's id. `commit` is the code the run tested
    and `started` when it was pinned; None for a local run, which skips
    nothing."""
    opened: list[int | None] = []
    run = run_url.rstrip("/").split("/")[-1]
    failed = [game for game, verdict in results.items() if not verdict.solved]
    if len(results) > 1 and len(failed) == len(results):
        opened.append(incident(
            github, "blocked", "LinkedIn blocked today's guest check",
            f"No game could be read today: LinkedIn may have blocked the guest browser or changed every page. Run: {run_url}. "
            f"Screenshots: `gh run download {run} -n daily`.",
            run_url, now, commit=commit,
        ))  # fmt: skip
    else:
        sent = [game for game in failed if results[game].reason == SENT_AWAY]
        for game in (game for game in failed if game not in sent):
            title = titles.get(game, game)
            if started and (fixed := _closed_since(github, f"game:{game}", started)):
                print(
                    f"Watcher: skipped {title}: its incident #{fixed.number} was closed at {fixed.closed:%Y-%m-%d %H:%M}, "
                    f"after this run started at {started:%Y-%m-%d %H:%M}, so the run tested code from before the fix. "
                    "The next daily run files it if it still fails.",
                    flush=True,
                )
                continue
            why = f"Reason: {results[game].reason}. The page was at {results[game].final_url} when the check ended."
            opened.append(incident(
                github, f"game:{game}", f"{title} no longer reads or solves today's board",
                f"The daily guest check couldn't read or solve today's {title} board.\n\n{why}\n\nRun: {run_url}. "
                f"What it saw is checks/{game}.png in the run's `daily` artifact: `gh run download {run} -n daily`.",
                run_url, now, again=why, commit=commit,
            ))  # fmt: skip
        try:
            lasting = _lasting(github, sent, run, now)
        except Exception as error:  # the run's other incidents must still be filed
            print(f"Watcher: can't read the earlier daily runs, so no redirect is reported: {error}", flush=True)
            lasting = []
        if lasting:
            listed = "\n".join(
                f"- {titles.get(game, game)}: from {results[game].url} to {results[game].final_url}" for game in lasting
            )
            why = (
                f"Sent away on {STREAK} daily runs in a row:\n\n{listed}\n\nThe engine may be fine: check whether "
                "the page still opens as a guest before touching it."
            )
            opened.append(incident(
                github, "sent-away", "LinkedIn sends the guest away",
                "LinkedIn keeps sending the guest away from a game's page, so the daily check never gets to its board."
                f"\n\n{why}\n\nRun: {run_url}.",
                run_url, now, again=why, commit=commit,
            ))  # fmt: skip
    if ci_failed:
        opened.append(incident(
            github, "ci", "The tests fail on main", f"The latest test run on main failed. Seen by {run_url}.",
            run_url, now, commit=commit,
        ))  # fmt: skip
    silent = [
        issue for issue in github.open_issues()
        if issue.stage in AT_WORK and not {NEEDS_HUMAN, BLOCKED} & issue.labels and now - issue.updated > SILENCE and _key(issue.body) != "team"
    ]  # fmt: skip
    if silent:
        listed = "\n".join(f"- #{issue.number} {issue.title} ({issue.stage}, last change {issue.updated:%Y-%m-%d %H:%M})" for issue in silent)
        opened.append(incident(
            github, "team", "The team hasn't worked on its tasks for a day",
            f"These tasks wait for an agent but nothing happened to them for {SILENCE.total_seconds() / 3600:.0f} hours. "
            f"Is the owner's machine off, or did the orchestrator stop?\n\n{listed}",
            run_url, now, commit=commit,
        ))  # fmt: skip
    return [number for number in opened if number is not None]
