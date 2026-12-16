# The agent team

A small team of Claude agents keeps this repo growing and working. When
LinkedIn launches a new logic game, the team builds its engine test-first,
reviews it, and gets it ready to merge. When a built game stops reading
today's board, it fixes it. The owner approves every merge.

The words are defined in [GLOSSARY.md](../GLOSSARY.md). The decisions behind
the design are in [docs/adr](../docs/adr).

## The pipeline

```
GitHub Actions, daily (daily.yml)        the owner's machine (python -m team run)
  Scout   ─ new game on the hub ─┐
  Watcher ─ a game fails today ──┼─► issue ─► Project Manager ─► Developer ⇄ Reviewer ─► Operator ─► owner approves ─► merged
  the owner ─ any task ──────────┘            (triage)           (≤ 3 reviews)                        (on GitHub)
```

| Stage | Who | When it's done |
|---|---|---|
| triage | Project Manager (Sonnet) | develop · ops · split · wait for #n · declined (a knowledge game) · needs-human · done |
| develop | Developer ×2 (Opus) | builds test-first, plays once as a guest, pushes → review |
| review | Reviewer ×2 (Opus) | its review goes on the PR: approve → ops · changes → develop; after the third, the owner decides |
| ops | Operator ×1 (Sonnet) | merge main, tests, CI → ready |
| ready | the owner | approves the PR: the orchestrator merges it and closes the task |
| split | the orchestrator | files the parts as sub-issues and starts each once the one before is closed; closes the task after the last |

- **GitHub is the only state.** A task is an issue, and its stage is a label.
  The team's account is the assignee of every task it works on, and stays so
  once the task is done, unless someone was assigned already.
  What routing must remember (failed runs, reviews, branches, Claude sessions)
  is in the bot's comments, as a hidden marker under the readable text.
- **Routing is fixed code** ([orchestrator.py](orchestrator.py)). Agents use
  judgement only inside their own stage, and end with a verdict in a fixed
  format.
- **Each agent** is the `claude` CLI, run headless in its task's own git
  worktree. Its role's prompt is [roles/](roles), and it may use only its
  role's tools ([roles.py](roles.py)): anything else is refused, never asked.
- **A task too large for one PR** is split by the Project Manager into 2 to 6
  parts, with the to-tickets skill: the orchestrator puts the installed skill
  into its prompt, and [roles/project-manager.md](roles/project-manager.md)
  replaces the skill's quiz and publishing, since nobody answers and only the
  orchestrator files issues. The parts are the task's sub-issues, done one at
  a time: each waits as `blocked` until the one before it is closed.
- **Waiting for another task.** The Project Manager may answer "wait for
  #n" (with the stage the task goes on in): the task gets that stage and the
  `blocked` label, and isn't started. The orchestrator removes `blocked` by
  itself once #n is closed, as it does for the parts of a split task, and the
  task runs as usual. If #n isn't an open issue, or is the task itself, the
  task goes to the owner as `needs-human`, with a comment saying why.
- **A stuck Developer or Operator** doesn't go to the owner at once: the task
  goes back to the Project Manager (stage triage), whose prompt has the stuck
  comment and the open issues and PRs with their stage and labels. It answers
  wait for #n, a new brief (develop or ops), done or declined (another task
  covers it), or needs-human, only when the decision is the owner's. It gets
  **one try per task**: the hidden marker of the hand-back stays in the bot's
  comments, so a restart forgets nothing, and a task stuck again afterwards
  goes to the owner, in the stage it was stuck in. A Reviewer has no stuck
  verdict: the third review that doesn't approve goes to the owner.
- **Every role may read tickets**: `gh issue view`, `gh issue list`,
  `gh pr view` and `gh pr list`, and none of their write commands.
- **What an agent finds** outside its task, such as a bug from history, goes
  in its verdict, at most two a run. The orchestrator files each as a new
  issue that waits for the owner. Agents never file issues themselves.
- **Queue order**: incidents, then new games, then the rest. A run that fails
  is retried once; a second failure goes to the owner. At Claude's usage
  limit, the team pauses until the limit resets.
- **The Scout and the Watcher** are plain scripts, not agents
  ([scout.py](scout.py), [watcher.py](watcher.py), [daily.py](daily.py)).
  They run on GitHub at a random time each day, open each LinkedIn page once
  as a guest, and stop at the first sign of a block. LinkedIn now and then
  sends the guest away from a game's page, so the Watcher reports that only
  for a game sent away on 3 daily runs in a row, in one shared incident.
  Every incident names the commit the run tested. A failing game whose last
  incident was closed after the run started is not filed, since the run tested
  code from before the fix; the next daily run files it if it still fails.

## Running it

```
uv run python -m team labels     # once: the labels the team uses
uv run python -m team run        # the orchestrator; the board is on http://127.0.0.1:8765
uv run python -m team stop
.\team\install.ps1               # or: start it at every logon (-Remove to undo)
```

The board shows every agent at work (its role, task, stage, model, time and
latest step) with its live log and its prompt, what waits for the owner, the
queue, recent runs, and the orchestrator's latest problems. Each recent run
shows its role, when it started, its task, its model, how it ended (ready,
stuck, approve, changes, ..., or running, stopped, error) and its verdict's
title and summary, with the summary's markdown rendered. It follows the
system's light or dark theme. Each run's raw output is in ~/.linkedin-games/team/logs, and
the orchestrator's own log is ~/.linkedin-games/team/orchestrator.log.

## When it's your turn

The team mentions you on GitHub, and the board lists the task under
"Waiting for you".

- **A PR is ready** (`stage:ready`, with a review request): approve it and
  the orchestrator merges it within a minute. Request changes instead, and
  the task goes back to the Developer with your review.
- **A question** (`needs-human`): the Project Manager can't tell if a game
  is a logic game, or can't tell what a task needs or whether it may wait; a
  Developer or Operator is stuck a second time (the first time, the Project
  Manager tries to sort it out); a run failed twice, the third review didn't
  approve, or a merge failed. Answer in
  a comment on the issue, then remove the `needs-human` label. The task goes
  on where it stopped, and the agent reads your comment. A Developer picks up
  its own earlier session. You can answer on the PR too.
- **Something an agent found** (a new issue with `needs-human`): remove the
  label to give it to the team, or close it.
- **A split task**: nothing to do, but you may edit a part before it starts,
  or close one to skip it.

## Setup

1. A GitHub account for the agents, added to the repo as a collaborator. It
   needs a classic token with the `repo` and `workflow` scopes.
2. `~/.linkedin-games/team.env`, outside the repo:
   ```
   GH_TOKEN=ghp_...
   TEAM_BOT=<the account's login>
   TEAM_BOT_EMAIL=<its email>
   ```
   The orchestrator and every agent act as that account. Commits are its own,
   and git pushes use its token.
3. Branch protection on main that requires one approving review. The bot's
   PRs then merge only once the owner approves them.
4. Claude Code signed in with the owner's own subscription.

## Safety

- Only issues opened by the owner, the bot or the daily workflow are worked
  on, and only their comments reach an agent. Anyone can open an issue on a
  public repo, so this keeps strangers from steering the agents.
- Agents never use the owner's LinkedIn account. They only go to LinkedIn as
  a guest, in a fresh browser ([ADR 0002](../docs/adr/0002-agents-never-use-the-linkedin-account.md)).
- The Developer's permissions refuse a force push, not only its instructions:
  it may push only with `git push -u origin HEAD` or `git push origin HEAD`,
  so the commits the Reviewer saw stay as they are. The Operator keeps
  `--force-with-lease` for its rebase onto main.
- The permission lists are guardrails, not a sandbox: `uv run` runs any
  Python. The real limits are branch protection, the bot's own
  account, and the owner's review.
