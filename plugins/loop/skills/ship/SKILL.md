---
name: ship
description: Deliver a backlog item end-to-end — plan, build, verify, close out the docs, commit. Use when asked to "do B-nn", "next item", or hand over any feature-sized chunk of work.
---

# Shipping a backlog item

The full delivery loop for one item from the backlog. Keep the order, and
don't skip the close-out: it keeps the backlog truthful across sessions.

The project's own CLAUDE.md, docs and skills say how to work in this project. Where
they are more specific than this skill, follow them, except for the "Unattended
runs" section below, which always wins there.

## 1. Scope

Read the backlog row (or `docs/backlog/<ID>.md`, if the project has one file per item) and, if it links one, its plan in `docs/plans/`. Restate in two
or three sentences what will be built and what's out of scope, then go ahead. If the
plan is older than something it depends on, check it against what that became before you
build, and correct it where the two don't fit. If the
item depends on one that hasn't shipped, stop and say so instead of quietly building
that too.

## 2. Build

Follow the plan. Deviate when the code demands it, but **say so out loud and in the
plan** when you close out. Never break a rule the project calls an invariant.

## 3. Verify

If the project has a verify skill, run it in full. Otherwise run its tests and every
other check its pull requests run, and add tests that would fail without your change.
If the plan gives examples with a right outcome, each one becomes a test, unchanged.
Look at anything visual in the real app when you can: if the project has a command
that drives the app in a headless browser, use it, and add your change to what it
checks.

## 4. Write the UAT (items marked `ask` only)

The user gets a short UAT for each finished item whose Feedback cell says `ask`. **They
judge; machines check.** Start by listing everything you would want to see confirmed,
then split it:

- **A test or a headless browser can settle it:** whether something shows, a number is
  right, a click works, text fits, a setting is saved, colors have enough contrast. Make
  it an automatic test or browser check now. Never send it to the user.
- **Only a person can settle it:** whether it makes sense without an explanation, whether
  it's what they wanted, whether it feels right or annoys, whether a number matches their
  real life, and anything that needs their own account, data or device.

Write the second kind to `docs/uat/<ID>.md`, one to five cases, a minute or less each:

```markdown
# UAT: Leave count

**Claude checked:** the cost of every trip pattern in the plan, and that the breakdown opens and fits on screen.

## 1. The cost matches your real life
**Do:** With your own calendar, open Getaway and find a trip like one you've taken.
**Judge:** Is that what it really cost you?
**Only you because:** nobody else knows how you spend your leave.
```

- **Do** says exactly where to go and what to do, starting from opening the app. Say
  whether to use their own data or the demo.
- **Judge** asks one question that a "no" would teach you something about. Never "does it
  work?".
- If you can't think of an honest "Only you because", it isn't a case.

Biryani's `check-uat.sh` checks the format, and a pull request without a good UAT is sent
back. In GitHub Actions, run it with `$BIRYANI/scripts/check-uat.sh` written out as a full
path.

## 5. Close out the docs

- **docs/BACKLOG.md:** move the row to **Done** with `✅ YYYY-MM-DD`.
  If `docs/backlog/ORDER.md` exists, set `status: done` in `docs/backlog/<ID>.md` instead, and
  leave `docs/BACKLOG.md` alone: a script writes it.
- **The plan:** record what shipped, any deviations, and what remains.
- **A journal, changelog or architecture doc:** update it if the project keeps one and
  its rules call for it.

## 6. Commit and push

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
- **Look at it the way the user will, before you open the pull request or push a fix.** If your
  change could show on screen and `.github/biryani/screens.cjs` exists, finish the change, then run
  exactly `node .github/biryani/screens.cjs --compare` with a timeout of 10 minutes. It's the whole
  browser check, so skip the project's own. It also opens the same views in `main`, and prints
  what looks different. The reviewer gets these very pictures, and a round there costs far more than
  one here.
  - Open what's under "Look at these", and hold it against the review criteria you were given. A
    criterion that is broken now and wasn't before gets sent back, and so does everything under "Your
    change broke this". Fix it, and run it again. Three times is enough.
  - If screen code changed but no picture did, and someone could see the change, add a view that
    shows it. If a view under "No longer checked" still matters, put it back.
  - No such script? Then open the pictures of the views you touched, in every theme and size.
- **Say what you did on purpose.** If a visual choice could be taken for a mistake, put a line in the
  commit message that starts with `Looks:` and gives the reason, such as `Looks: the button is
  bigger than the others, because the plan asks for a thumb-sized target`. The reviewer and
  whoever fixes this later haven't seen what you saw.
- **Don't touch `.github/` or `.claude/`.**
- If the item can't be built without a decision from the user, don't guess. Put the
  question in its **Needs you** cell (`needs_you` in its file), so later runs skip it and the user is asked, and
  open the pull request with only that change.
- **Pull request body:** what changes for the user, how you verified it, any deviations
  from the plan, and what you're least sure of.

## Several items at once

Ship them one at a time, the full loop for each, never one mega-diff.
