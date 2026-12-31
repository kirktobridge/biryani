# How it works

Claude works through a project's `docs/BACKLOG.md` on GitHub's machines, one step per
run, and asks you to try things when it needs to.

## One run

Each run first [brings the project up to date with Biryani](#versions-and-updates).
Then [build.yml](../.github/workflows/build.yml) runs a plain script,
[decide.sh](../scripts/decide.sh), that takes the first of these that applies. Before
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
[review.yml](../.github/workflows/review.yml) has a separate Claude session with
read-only access review the change, and merges it if that passes too.

**Runs go back to back.** When a pull request merges or needs fixing, or a run stops
partway through an item, the next run starts right away. The timer picks things up
again after a skipped turn, a failure or a cancelled run. How often it does is `every` in
[policy.json](../policy.json), and [the README](../README.md#the-timer) says how to set it up.

## Your part

- **Talk an idea through** when it's big or vague: New issue → **Talk through an idea**
  opens a chat with Claude, filled in and ready. It asks a few short rounds of
  questions, plays back what it understood, and after your OK the idea goes into the
  backlog and gets built. If you can say it in two sentences, use the form instead.
  It's saved once the chat gives you a link to a pull request. No link, not saved.
- **OK ideas before they're built.** Anything you didn't ask for yourself waits in
  the backlog's "Needs you" column with an example and the risk. Your answer in a
  playtest issue, or in a chat with Claude, releases it.
- **UAT issues** appear when an item marked `ask` in the backlog's Feedback column
  ships. Each has one to five short cases about that one feature: do this, then judge
  that. Tick **Good** or **Not right**, comment if you like, and close it.
- **Talk feedback through** when a tick or a comment isn't enough. In a UAT there is a link under
  each case and one for the whole issue, and "Questions before I build" has the same. It opens a
  chat that knows which one you mean and reads your ticks. Once you agree, it saves the change,
  leaves a note and closes the issue. Want to judge the other cases later? Then it stays open,
  and when you close it only the rest is sorted.
- **"Ready to playtest"** appears when nothing is left to build. It has a **Start**
  box and no list, so it can wait as long as you like without costing anything or
  going out of date. Close it without starting to skip the round.
- **Start** has Claude check the reviewer's notes against the app as it is right then,
  and put a short Q&A in the same issue. Tick your answers, comment with what you
  noticed, then **close the issue**. Whatever is still ticked gets built, so untick
  everything if you want none of it.
- **"Questions before I build" issues** appear when your feedback or a plan leaves
  something only you can decide. Tick or comment, then close it. Only the items it
  names wait for you.
- **Feedback at any other time:** Issues → New issue → **Idea or feedback**. It's
  sorted as soon as you submit it, and the issue closes by itself.
- **Pull requests assigned to you** need a decision. Claude stops on a pull
  request after four rounds, if it can't make progress, or if its checks never
  started. It labels it `needs-you` and says why in a comment. Remove the label to
  give it four new rounds.

### UAT or playtest?

| | UAT | Playtest |
|---|---|---|
| Question | Did we build this right? | Is this the right app, and what's next? |
| Covers | One feature that just shipped | The whole app |
| Format | A few cases: do this, judge that | Free roaming, and a short Q&A |
| Leads to | Fixes | New ideas and priorities |

**You judge, machines check.** Whatever a test or a headless browser can settle has to be
an automatic check, never a UAT case. What's left is what needs a person: does it make
sense, does it feel right, does it match your real life. A script
([check-uat.sh](../scripts/check-uat.sh)) sends work back when a UAT is missing or half
written, before the reviewer spends any time on it, and the reviewer sends back cases
that a machine could do.

### Which one first?

Any order works. While a playtest is under way, the app holds still, and nothing you
write gets lost.

| What you do | What happens |
|---|---|
| Close a UAT with everything Good and no comment | Nothing. It's done |
| Close a UAT with a "Not right" or a comment | It's sorted into the backlog and built |
| Talk a UAT through in a chat | The chat saves it and closes the UAT. The loop doesn't sort it again |
| Talk about one case, and close the UAT yourself later | Only the other cases and new comments are sorted |
| Close a UAT with a "Not right", then tick Start | It's sorted first, then the Q&A takes it into account |
| Tick Start with UATs still open | The playtest links to them. They stay open and optional |
| Close a UAT during a playtest | It's sorted after you close the playtest |
| Tick Start while something is being built | That finishes first, and nothing new starts |
| Tick Start over the usage limit | The Q&A waits until there is room |
| Send the feedback form during a playtest | It's sorted after you close the playtest |
| Tick Start, then walk away | After 24 hours building goes on. The Start box comes back, unless you had ticked or written something |

## Versions and updates

Projects point at a label, `v1`, instead of an exact version. Nothing you merge here
reaches them until you press **Release** (Actions → Release → Run workflow):

1. It runs all the tests.
2. It checks that `v1` still fits every project's workflow files. GitHub refuses to
   start a run that needs a permission, secret or required input the project doesn't
   give, and then the loop would stop without telling you. If anything doesn't fit, it
   says what, and moves nothing.
3. It names this version `v1.0`, `v1.1` and so on, and moves `v1` to it.

**To go back**, press Release and fill in an earlier one, such as `v1.2`. It gets the same
check, because a project may already use something the earlier version doesn't have.

Each project then updates itself at the start of its next run, with a plain script:

| What | How |
|---|---|
| Workflows, scripts and Claude's instructions | Always come from `v1` |
| The issue types, and Biryani's part of CLAUDE.md | Written to the project's `main` in one commit, if they differ and `auto_update` is on |
| The scripts that check the screens | The same, if the project has `screens` in `.github/biryani.json` |
| The project's workflow files | Never changed for you: the loop isn't allowed to |
| Backlog, settings, tests, the rest of CLAUDE.md | Never touched |

Those updates have no pull request of their own: pressing Release was your OK. If
something is left for you, such as `auto_update` being off, a workflow file that lacks
something new, or a `v2`, you get **one** issue. It closes by itself once it's sorted
out. If you close it, you won't hear about the same thing again.

**The promise:** moving `v1` never needs a change to a project's workflow files. Anything
that does becomes `v2`, and projects on `v1` keep running as they are.

## Limits

- Automatic runs skip their turn at `max_usage` in [policy.json](../policy.json), and
  stop while a project is `paused`. Runs you start by hand only stop when your Claude
  limit is reached. Each run's summary shows both percentages.
- The home server reads your usage every 5 minutes with Claude Code's own `/usage`, which
  costs nothing, and saves it in each project as the `CLAUDE_USAGE` variable. A run without a
  reading from the last 15 minutes sends Claude one tiny request instead. Its summary says
  which it was. After a project was at its limit, the server also starts it within about five
  minutes of there being room again, instead of at its next turn. The server needs [a Claude login](../README.md#reading-usage-for-free) for this.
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
  item](#one-file-per-item). [backlog.py](../scripts/backlog.py) checks it when a chat saves something,
  when feedback is sorted, before each review and before each merge.
- `docs/BACKLOG.md` is written from those files. The scripts that decide what's next read that page.
- The project's checks are a job named `checks`.
- `auto/…` branches belong to the loop. The kinds are listed in
  [branch-names.sh](../scripts/branch-names.sh): `auto/run-…`, `auto/triage-…` and
  `auto/saved-…` are its own, and `auto/idea-…` is a chat's.
- Biryani's part of CLAUDE.md sits between `<!-- biryani:start` and `<!-- biryani:end -->`.

## Backlog changes from a chat

The loop only picks up a chat's change under an `auto/idea-…` name. Nobody has to remember
that:

| Step | What it does | Depends on Claude? |
|---|---|---|
| The chat link and CLAUDE.md | Allow the branch, and point to the script | Yes |
| [save-idea.sh](../scripts/save-idea.sh) | Makes the name, refuses anything but the backlog and plans, puts it on the newest `main`, opens the pull request | Only on running it |
| [check-name.sh](../scripts/check-name.sh), on each pull request | A backlog change under another name fails, and is assigned to you | No |
| [find-strays.sh](../scripts/find-strays.sh), at the start of each run | Backlog changes on a branch without a pull request, an hour old or more: you get one issue | No |

- The last two only tell you. They merge nothing, because you may not have OK'd it.
- **To hold a change back**, make its pull request a draft. When you mark it as ready, the
  next run has it reviewed.
- What a chat never sent to GitHub, nothing can find.
- **After a chat about a UAT or a question**, [finish-talk.sh](../scripts/finish-talk.sh) comments,
  adds the `triaged` label and closes the issue. It first checks that the pull request is really
  there. If it isn't, the issue stays open and your feedback still counts.

## One file per item

Every item is a file of its own in `docs/backlog/`, and [backlog.py](../scripts/backlog.py) writes
`docs/BACKLOG.md` from them: the page with everything in order.

| What | How |
|---|---|
| **A project that still has one table** | The next run without open work converts it, in one commit. It changes nothing unless the new page says exactly what the old one said |
| **Numbers** | A new item is `new-some-words.md` until it's merged. Then a script gives it the next number, and a comment on the pull request says which. Numbers are never used twice |
| **The order** | `docs/backlog/ORDER.md` is yours: it goes first, from top to bottom. After that come fixes, then what the most others wait for, then small before large. What an item needs always goes before it |
| **Dependencies** | Written down under `depends_on`. An item can't be built before what it needs, and items can't wait for each other in a circle |
| **Dropping something that another item needs** | A chat refuses and asks you. If nobody is there, the other item waits with a question for you |
| **An item or its plan changes while it's being built** | It isn't merged as it was. It goes back to Claude, or to you if it was put on hold. A chat's hold counts as soon as its pull request is open |
| **The same idea twice, in other words** | A chat and the reviewer compare new items with every title. If others land after that, Claude compares those too, just before the merge. With nobody there, the new item is saved on hold with a question for you, never merged or dropped |
| **Something shipped that a plan was written before** | If the item depends on it, the builder is told to check the plan against it first ([backlog.py](../scripts/backlog.py) `reread`) |
| **Someone merges by hand** | The next run tidies up. If the backlog doesn't add up, runs fail and say why, and after two you get an issue |

What can still slip through: a dependency that nobody wrote down, and a lookalike that Claude
doesn't recognize.

**Going back to an older version of Biryani:** v1.7 to v1.15 only keep one file per item if
`.github/biryani.json` has `"backlog": "files"`. Without it, they turn the files back into one table.
So Scheddy still has that line, and this version ignores it. Anything older than v1.7 can't read the files.

## Checking the screens

Off, unless a project names its list of views under `screens` in `.github/biryani.json`. Then
[a script](../synced/.github/biryani/screens.cjs) opens every view in a headless browser, checks it,
and saves a picture for the reviewer. No Claude.

| Whose | What |
|---|---|
| **Biryani's** | Starting and stopping the app, opening several views at once, waiting until a page is ready, and what counts everywhere: the texts a view must show, no errors, not blank |
| **The project's** | The list of views with their sizes and themes, how to get to one, and checks of its own, such as how many columns there are |

- **The date the app sees is fixed**, in the list of views. Otherwise the pictures change every day,
  and a check can start failing by itself.
- One view that breaks doesn't stop the others, so one run shows everything that's wrong.
- The loop can add views, but can't change the script: it's in `.github/`.
- The project's `checks` job has to run it and upload `screenshots/` as an artifact with that name.

**The reviewer gets what changed, not everything.** On a pull request the script also opens the same
views in `main`, on the same machine. [Another one](../synced/.github/biryani/compare.cjs) compares
them and makes at most 20 pictures: new views, and before and after of each change. The same change
in several views counts as one. If more changed, the list says which were left out. If comparing
fails, the check still passes, and the reviewer picks from all of them.

| A view of the pull request | What it's compared with |
|---|---|
| Works in `main` too, also if it's new or has another name | The same view there |
| Its clicks don't work in `main` | `main`'s own view with that name |
| The same, and `main` has no view with that name | Nothing: the change made this screen, so what is wrong there is new |

**The builder sees the same pictures first.** Before it opens the pull request, Claude runs that
comparison itself with `node .github/biryani/screens.cjs --compare`, and fixes what looks off. A few minutes
of script time instead of another round.

**If code for a screen changed but no picture did**, the list says so, and so does the line under the
review. Either nobody can see the change, or no view shows it. It goes by the kind of file, such as
`.tsx`, `.css` or `.html`, so there's nothing to set up.

**A separate Claude looks at the pictures, and a script decides.** It gets only the pictures and the
project's criteria, and says for each one whether it's broken, where, and whether that was so before.
A reviewer who may also decide what matters notices flaws and then calls them minor: that let a box
through that the owner found later.

| What | What happens |
|---|---|
| The change breaks something in `review_criteria` | It goes back, with the place and what good would look like |
| The change breaks something in `review_notes` | It's noted under the review, folded away |
| It was like that before | Nothing. This change didn't do it |
| Text is newly cut off or on top of other text, or a button can't be reached | It goes back. [A script](../synced/.github/biryani/probe.cjs) finds these in the page itself, by any app's standard, so there's no list to maintain |
| It went back for its looks twice already | It's merged, and what's left goes on your next playtest |

Both lists are in `.github/biryani.json`, where the loop can't change them. [One more script](../scripts/pictures-seen.sh)
writes under the review how many of the pictures were really opened. It reads that from the record of
the run, not from what Claude says.

**The score.** [score.sh](../scripts/score.sh) counts per week how many changes were reviewed, how many were
sent back for looks or for something else, and what you found after a review had passed it. For that
last part, sorting your feedback marks what a review should have caught, and so does a chat about a
UAT. You can see it in the reply. It's in the summary of each run that sorts feedback. No file to maintain, and no Claude.

A fresh Claude does the fixing, so what it needs is written down: the reviewer says where and what
good would look like, the builder explains unusual choices in a `Looks:` line in the commit message, and
[the next reviewer](../scripts/last-review.sh) gets the earlier review.

**This only suits apps that run in a browser.** Taking the pictures and measuring the page do. Comparing
and judging them would work for any pictures. Without `screens`, the rest of the loop is the same.

## Good to know

- In a public repo, issues, run logs (with your usage percentages) and screenshots are
  public too.
- **Nothing the loop merges was tested against an older `main`.** [land.sh](../scripts/land.sh)
  combines a reviewed pull request with the newest `main`, and only pushes that if it's what the
  checks ran on. If `main` moves in that very moment, GitHub refuses the push and the script starts
  over. If more than the backlog differs, the next run does the checks again on both together
  ([recheck.sh](../scripts/recheck.sh)). If they fail, Claude fixes it like any other pull request.
  This needs the list of `checks` in `.github/biryani.json`. Without it, such a change lands
  untested, and you get an issue that says the list is missing.
- **Claude gets the log of a failed check.** It may not fetch that itself, so a script
  ([failed-log.sh](../scripts/failed-log.sh)) puts the end of it ready before a fix.
- **What you merge yourself on GitHub skips all that.**
- **Changes to different backlog items don't conflict**, because each is a file of its own. Two
  different changes to the *same* item do, and go back to Claude.
- **Your feedback can't get lost unnoticed.** Once Claude has sorted it,
  [save-triage.sh](../scripts/save-triage.sh) saves the change, opens the pull request and replies
  on the issue. [confirm.sh](../scripts/confirm.sh) adds the `triaged` label only if that pull
  request exists, or if the script saw that nothing had to change. Otherwise the run fails, its log
  says which commands were refused, and the feedback is sorted again.
- Only feedback from you and people with access to the repo is used. The issues the
  loop opens are locked, so strangers can't comment on them.
