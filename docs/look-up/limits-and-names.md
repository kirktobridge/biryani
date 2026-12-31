# Limits and names

## Limits

- Automatic runs skip their turn at `max_usage` in [policy.json](../../policy.json), and
  stop while a project is `paused`. Runs you start by hand only stop when your Claude
  limit is reached. Each run's summary shows both percentages.
- The home server reads your usage every 5 minutes with Claude Code's own `/usage`, which
  costs nothing, and saves it in each project as the `CLAUDE_USAGE` variable. A run without a
  reading from the last 15 minutes sends Claude one tiny request instead. Its summary says
  which it was. After a project was at its limit, the server also starts it within about five
  minutes of there being room again, instead of at its next turn. The server needs [a Claude login](../how-to/set-up-the-timer.md#reading-usage-for-free) for this.
- If your usage can't be read, automatic runs skip their turn too. The first time leaves an
  issue, the second time in a row notifies you, and it closes itself once a reading works.
  Runs you start by hand go ahead.
- The check happens before the work starts, so one run can still go past the limit.
  Reviews aren't checked.
- One item per run, one run at a time per project.
- **Unfinished work is kept.** Claude gets 50 minutes per run, because its access to
  GitHub lasts an hour. If it runs out of time or usage, a script saves everything to
  the item's `auto/run-…` branch, and the next run carries on from there. After six runs
  on one item, you're asked to take a look. To drop an unfinished item, delete its branch.
- After two failures in a row, automatic runs stop and you're assigned the "A build run
  failed" issue. Close it to carry on. Running out of usage doesn't count as a failure.
- Changes Claude makes to `.github/`, `.claude/` or CLAUDE.md are never merged for you.

## Names Biryani relies on

- The default branch is `main`, and the backlog is in `docs/backlog/`, [one file per
  item](../understand/backlog.md#one-file-per-item). [backlog.py](../../scripts/backlog.py) checks it when a chat saves something,
  when feedback is sorted, before each review and before each merge.
- `docs/BACKLOG.md` is written from those files. The scripts that decide what's next read that page.
- The project's checks are a job named `checks`.
- `auto/…` branches belong to the loop. The kinds are listed in
  [branch-names.sh](../../scripts/branch-names.sh): `auto/run-…`, `auto/triage-…` and
  `auto/saved-…` are its own, and `auto/idea-…` is a chat's.
- Biryani's part of CLAUDE.md sits between `<!-- biryani:start` and `<!-- biryani:end -->`.
