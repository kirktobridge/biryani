# What a run does

Claude works through a project's `docs/BACKLOG.md` on GitHub's machines, one step per
run, and asks you to try things when it needs to.

## What it picks

Each run first [brings the project up to date with Biryani](updates.md).
Then [build.yml](../../.github/workflows/build.yml) runs a plain script,
[decide.sh](../../scripts/decide.sh), that takes the first of these that applies. Before
using Claude, it checks how much of your plan is left:

| What it finds | What happens | Uses Claude? |
|---|---|---|
| Claude's pull request is waiting for checks, or for you | Stops | No |
| Claude's pull request failed, or conflicts with `main` | A script merges `main` into it, then Claude fixes what's left | Yes |
| Claude's review was cut off | Restarts the review | Yes |
| Claude's pull request passed, but `main` changed before it could be merged | A script runs the project's checks again on both together, then merges it | No |
| The same, and other items landed in the backlog since the review | Claude first compares those with the new ones in it | One short question |
| A playtest is under way | Stops, so the app holds still | No |
| You ticked Start in the playtest issue | Sorts waiting feedback, then prepares the Q&A | Yes |
| An item an earlier run didn't finish | Carries on with it | Yes |
| Feedback: a playtest issue you closed, or a form you sent | Turns it into backlog items | Yes |
| An open backlog item | Builds it and opens a pull request | Yes |
| Nothing to build | Offers you a playtest, once | No |

The project's own checks then run on the pull request. If they pass,
[review.yml](../../.github/workflows/review.yml) has a separate Claude session with
read-only access review the change, and merges it if that passes too.

**Runs go back to back.** When a pull request merges or needs fixing, or a run stops
partway through an item, the next run starts right away. The timer picks things up
again after a skipped turn, a failure or a cancelled run. How often it does is `every` in
[policy.json](../../policy.json), and [this page](../how-to/set-up-the-timer.md) says how to set it up.

## Good to know

- In a public repo, issues, run logs (with your usage percentages) and screenshots are
  public too.
- **Nothing the loop merges was tested against an older `main`.** [land.sh](../../scripts/land.sh)
  combines a reviewed pull request with the newest `main`, and only pushes that if it's what the
  checks ran on. If `main` moves in that very moment, GitHub refuses the push and the script starts
  over. If more than the backlog differs, the next run does the checks again on both together
  ([recheck.sh](../../scripts/recheck.sh)). If they fail, Claude fixes it like any other pull request.
  This needs the list of `checks` in `.github/biryani.json`. Without it, such a change lands
  untested, and you get an issue that says the list is missing.
- **Claude gets the log of a failed check.** It may not fetch that itself, so a script
  ([failed-log.sh](../../scripts/failed-log.sh)) puts the end of it ready before a fix.
- **Only three kinds of pull request wait for you to merge them:** one that changes Claude's own rules
  or automation (`.github`, `.claude`, `CLAUDE.md`), one where a chat itself changed more than the
  backlog and plans, and one with a branch name the loop doesn't know. An item on hold, something
  that keeps failing, or a merge that GitHub refuses comes to you too. A project can also turn
  automatic merging off. If the loop has to fix something else to get a chat's idea through, such as
  a test that broke on `main`, it still merges by itself.
- **What you merge yourself on GitHub skips all that.**
- **Changes to different backlog items don't conflict**, because each is a file of its own. Two
  different changes to the *same* item do, and go back to Claude.
- **Your feedback can't get lost unnoticed.** Once Claude has sorted it,
  [save-triage.sh](../../scripts/save-triage.sh) saves the change, opens the pull request and replies
  on the issue. [confirm.sh](../../scripts/confirm.sh) adds the `triaged` label only if that pull
  request exists, or if the script saw that nothing had to change. Otherwise the run fails, its log
  says which commands were refused, and the feedback is sorted again.
- Only feedback from you and people with access to the repo is used. The issues the
  loop opens are locked, so strangers can't comment on them.
