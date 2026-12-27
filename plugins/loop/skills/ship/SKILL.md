---
name: ship
description: Deliver a backlog item end-to-end — plan, build, verify, close out the docs, commit. Use when asked to "do B-nn", "next item", or hand over any feature-sized chunk of work.
---

# Shipping a backlog item

The full delivery loop for one item from `docs/BACKLOG.md`. Keep the order, and
don't skip the close-out: it keeps the backlog truthful across sessions.

The project's own CLAUDE.md, docs and skills say how to work in this project. Where
they are more specific than this skill, follow them, except for the "Unattended
runs" section below, which always wins there.

## 1. Scope

Read the backlog row and, if it links one, its plan in `docs/plans/`. Restate in two
or three sentences what will be built and what's out of scope, then go ahead. If the
item depends on one that hasn't shipped, stop and say so instead of quietly building
that too.

## 2. Build

Follow the plan. Deviate when the code demands it, but **say so out loud and in the
plan** when you close out. Never break a rule the project calls an invariant.

## 3. Verify

If the project has a verify skill, run it in full. Otherwise run its tests and every
other check its pull requests run, and add tests that would fail without your change.
Look at anything visual in the real app when you can.

## 4. Close out the docs

- **docs/BACKLOG.md:** move the row to **Done** with `✅ YYYY-MM-DD`.
- **The plan:** record what shipped, any deviations, and what remains.
- **A journal, changelog or architecture doc:** update it if the project keeps one and
  its rules call for it.

## 5. Commit and push

One commit per coherent change, in the project's own commit style.

## Unattended runs

When running in GitHub Actions (`$GITHUB_ACTIONS` is `true`), these replace anything
above, or in the project's docs, that differs.

- **Never push to `main` and never merge.** Stay on the branch you were given,
  commit there, `git push -u origin HEAD`, then open a pull request against `main`
  with `gh pr create`.
- **One item per run.** If its plan has parts that are useful by themselves, ship the
  first one: leave the backlog row open and say in the plan what remains.
- **Save as you go.** A run can be cut off at any moment, and the next one only has
  your commits to go on. After each piece that works, commit and
  `git push -u origin HEAD`. In the message body, say what's done, what's next, and
  anything you tried that didn't work. Open the pull request only when the item is
  finished.
- **Everything is already installed.** Skip any step that sets up the machine.
- **Let the reviewer see it.** If the project's checks take screenshots and your change
  adds a view they don't show, add it to them.
- **Don't touch `.github/` or `.claude/`.**
- If the item can't be built without a decision from the user, don't guess. Put the
  question in its **Needs you** cell, so later runs skip it and the user is asked, and
  open the pull request with only that change.
- **Pull request body:** what changes for the user, how you verified it, any deviations
  from the plan, and what you're least sure of.

## Several items at once

Ship them one at a time, the full loop for each, never one mega-diff.
