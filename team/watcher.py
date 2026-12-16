"""The Watcher: turns problems into incidents. It watches the daily guest
check of every built game, the tests on main, and the team itself (tasks
nobody has touched for a day: the owner's machine is off, or the
orchestrator died). One problem keeps one open incident; seeing it again
adds a comment. An incident names the commit the run tested, and a game's
incident closed after the run started is not filed again: the run tested code
from before the fix."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Protocol

from engines.play.verdict import SENT_AWAY, Verdict

from .model import BLOCKED, DEVELOP, INCIDENT, NEEDS_HUMAN, OPS, REVIEW, TRIAGE, Issue

MARK = re.compile(r"<!-- watch (\{.*?\}) -->")
AT_WORK = {TRIAGE, DEVELOP, REVIEW, OPS}  # stages where an agent should be busy
SILENCE = timedelta(hours=24)


class GitHub(Protocol):
    def open_issues(self) -> list[Issue]: ...
    def all_issues(self, label: str) -> list[Issue]: ...
    def create_issue(self, title: str, body: str, labels: set[str]) -> int: ...
    def comment(self, number: int, body: str) -> None: ...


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


def _why(verdict: Verdict) -> str:
    """Why a game's check failed and where its page was, for its incident.
    A redirect says the engine may be fine, so nobody fixes one for nothing."""
    why = f"Reason: {verdict.reason}. The page was at {verdict.final_url} when the check ended."
    if verdict.reason == SENT_AWAY:
        why += (
            f"\n\nLinkedIn sent the guest from {verdict.url} to {verdict.final_url}, so the engine may be fine. "
            "Check whether the page still opens as a guest before touching the engine."
        )
    return why


def _key(body: str) -> str | None:
    found = MARK.search(body)
    return json.loads(found.group(1)).get("watch") if found else None


def watch(
    github: GitHub, results: dict[str, Verdict], titles: dict[str, str], run_url: str, now: datetime, ci_failed: bool = False,
    commit: str = "", started: datetime | None = None,
) -> list[int]:  # fmt: skip
    """File today's incidents. `results` says, per game, whether the guest
    check read and solved today's board, and if not, where the page was and why.
    `commit` is the code the run tested and `started` when it was pinned; None
    for a local run, which skips nothing."""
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
        for game in failed:
            title = titles.get(game, game)
            if started and (fixed := _closed_since(github, f"game:{game}", started)):
                print(
                    f"Watcher: skipped {title}: its incident #{fixed.number} was closed at {fixed.closed:%Y-%m-%d %H:%M}, "
                    f"after this run started at {started:%Y-%m-%d %H:%M}, so the run tested code from before the fix. "
                    "The next daily run files it if it still fails.",
                    flush=True,
                )
                continue
            why = _why(results[game])
            opened.append(incident(
                github, f"game:{game}", f"{title} no longer reads or solves today's board",
                f"The daily guest check couldn't read or solve today's {title} board.\n\n{why}\n\nRun: {run_url}. "
                f"What it saw is checks/{game}.png in the run's `daily` artifact: `gh run download {run} -n daily`.",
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
