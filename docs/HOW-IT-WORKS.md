# How it works

Claude works through a project's `docs/BACKLOG.md` on GitHub's machines, one step per
run, and asks you to try things when it needs to.

## One run

[build.yml](../.github/workflows/build.yml) starts with a plain script,
[decide.sh](../scripts/decide.sh), that takes the first of these that applies. Before
using Claude, it checks how much of your plan is left:

| What it finds | What happens | Uses Claude? |
|---|---|---|
| Claude's pull request is waiting for checks, or for you | Stops | No |
| Claude's pull request failed, or conflicts with `main` | Fixes it | Yes |
| Claude's review was cut off | Restarts the review | Yes |
| An item an earlier run didn't finish | Carries on with it | Yes |
| Feedback: a playtest issue you closed, or a form you sent | Turns it into backlog items | Yes |
| An open backlog item | Builds it and opens a pull request | Yes |
| Nothing to build | Checks the reviewer's notes and opens a "Playtest time" issue, once | Yes |

The project's own checks then run on the pull request. If they pass,
[review.yml](../.github/workflows/review.yml) has a separate Claude session with
read-only access review the change, and merges it if that passes too.

**Runs go back to back.** When a pull request merges or needs fixing, or a run stops
partway through an item, the next run starts right away. The timer picks things up
again after a skipped turn, a failure or a cancelled run.

## Your part

- **OK ideas before they're built.** Anything you didn't ask for yourself waits in
  the backlog's "Needs you" column with an example and the risk. Your answer in a
  playtest issue, or in a chat with Claude, releases it.
- **"Try it" issues** appear as soon as an item marked `ask` in the backlog's
  Feedback column ships. Comment, then close it. The loop doesn't wait for you.
- **Playtest issues** are assigned to you, so GitHub notifies you. Claude has
  already checked the reviewer's notes and turned them into a short Q&A. Tick your
  answers, comment with what you noticed, then **close the issue**. That starts the
  sorting right away, even with the timer off. Whatever is still ticked gets built,
  so untick everything to skip the round.
- **"Questions before I build" issues** appear when your feedback or a plan leaves
  something only you can decide. Tick or comment, then close it. Only the items it
  names wait for you.
- **Feedback at any other time:** Issues → New issue → **Idea or feedback**. It's
  sorted as soon as you submit it, and the issue closes by itself.
- **Pull requests assigned to you** need a decision. Claude stops on a pull
  request after four rounds, or if it can't make progress, and labels it
  `needs-you`. Remove the label to have it try again.

## Limits

- Automatic runs skip their turn at `max_usage` in [policy.json](../policy.json), and
  stop while a project is `paused`. Runs you start by hand only stop when your Claude
  limit is reached. Each run's summary shows both percentages.
- The check happens before the work starts, so one run can still go past the limit.
  Reviews aren't checked.
- One item per run, one run at a time per project.
- **Unfinished work is kept.** Claude gets 50 minutes per run, because its access to
  GitHub lasts an hour. If it runs out of time or usage, a script saves everything to
  the item's `auto/run-…` branch, and the next run carries on from there. After six runs
  on one item, you're asked to take a look. To drop an unfinished item, delete its branch.
- After two failures in a row, automatic runs stop and you're assigned the "A build run
  failed" issue. Close it to carry on. Running out of usage doesn't count as a failure.
- Changes to `.github/`, `.claude/` or CLAUDE.md are never merged for you.

## Names Biryani relies on

- The default branch is `main`, and the backlog is `docs/BACKLOG.md`.
- The project's checks are a job named `checks`.
- `auto/…` branches belong to the loop.

## Good to know

- In a public repo, issues, run logs (with your usage percentages) and screenshots are
  public too.
- Only feedback from you and people with access to the repo is used. The issues the
  loop opens are locked, so strangers can't comment on them.
