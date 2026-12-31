# Roadmap

As of 2026-12-29. Update this when something is proven, decided or finished.

## The goal

Claude works through project backlogs by itself on the owner's subscription, without
slamming his usage. He does ideas, feedback and product vision. Biryani is the part
every project shares. [Scheddy](https://github.com/kirktobridge/scheddy) is the first.

## Seen working for real

Picking and building items, reviews that ask for changes, fixing them, merging, runs
starting the next run, saving and resuming unfinished work, retrying after a failure,
updating the live site, sorting feedback into the backlog, questions before building,
a UAT from start to finish, releasing `v1` with the button, Scheddy updating itself
from it, an idea talked through in a chat and merged by itself
([Scheddy #107](https://github.com/kirktobridge/scheddy/pull/107)), and the shared timer: the home server fetching it from `v1` and starting Scheddy
as often as `every` in `policy.json` says.

Since 2026-12-29: landing only what was tested with the newest `main`
([Scheddy #153](https://github.com/kirktobridge/scheddy/pull/153)), Claude fixing a check with its log
in hand ([#159](https://github.com/kirktobridge/scheddy/pull/159)), Scheddy's 119 items converted to one
file each, and the first one finished that way ([#160](https://github.com/kirktobridge/scheddy/pull/160)). New items getting
their number when they land ([#178](https://github.com/kirktobridge/scheddy/pull/178),
[#181](https://github.com/kirktobridge/scheddy/pull/181)), the page tidied up after a merge by hand, waiting at the usage
limit and going on after it reset, and the home server reading usage for free.

## Built, not seen for real

- Ticking **Start** on a playtest, its Q&A, and building pausing until it's closed
- The extra start by the home server once there is room again
- Skipping a turn when usage can't be read, and telling the owner the second time
- Stopping to ask for help after repeated failures
- The feedback form
- Talking feedback through: the links in UATs and question issues, the chat that starts from the
  issue, and the script that marks it as sorted and closes it. He did this by hand once, on
  [Scheddy #167](https://github.com/kirktobridge/scheddy/issues/167). Whether a chat is allowed to
  label and close an issue only shows the first time
- Saving a chat's backlog change with a script, the check on its branch name, the search for
  changes that never got a pull request, and holding one back as a draft
- Saving sorted feedback with a script, and sorting it again if nothing was saved. Two answers and
  a bug report got lost before that ([Scheddy #109](https://github.com/kirktobridge/scheddy/issues/109),
  [#120](https://github.com/kirktobridge/scheddy/issues/120))
- Checking again when `main` moved before a merge. Tested with a real git repo that stands in for
  GitHub, four changes at a time
- What happens when two backlog changes meet: the same item changed twice, or one put on hold
  while it's being built
- Comparing new items with what landed since the review, a chat's hold counting before it's merged,
  and telling the builder that a plan is older than what it depends on. Only the scripts around it
  are tested, not how well Claude recognizes the same idea
- Chats looking for earlier answers, for open work that an idea would undo, and for what the loop
  isn't allowed to do
- A separate look at the pictures that only says which criteria are broken, a script that decides what
  goes back, and measuring what is cut off, overlaps or can't be reached. Tried on past changes: it
  caught the stray box, the huge button and the wide panels, and sent back 1 in 12 of what he liked
- Opening the same list of screens in both versions, the builder comparing them before it opens the
  pull request, the score of the reviews, and the warning when screen code changed but no picture did.
  Tried on nine past changes: see [VISUAL-REVIEW.md](VISUAL-REVIEW.md#the-first-release-tried-on-past-changes)
- Going back with the Release button, and Release refusing a version that doesn't fit
- The one issue when a project is behind
- Claude being started on a pull request that has no stamp for [the map](../map) or the docs. The hook that
  stops a push was seen working on 2026-12-29
- Sorting out a clash with `main`: a script now merges `main` before Claude starts. Before
  that Claude was told to, but wasn't allowed to, so every clash ended up with the owner
  ([Scheddy #76](https://github.com/kirktobridge/scheddy/pull/76))

Tried on GitHub on 2026-12-28 with throwaway labels and branches: going back and forward
again with the release script, and GitHub refusing to start a run for each mismatch that
Release looks for.

## Next, in order

**A backlog that can't collide**, OK'd by the owner on 2026-12-29: done. All five steps are out:
landing only what was tested together, one file per item, Scheddy converted, comparing ideas by
meaning, and the code for merging tables removed. What hasn't come up for real yet is listed above.

His choices: a chat refuses to drop what another item needs, and with nobody there the other item
gets a question. His order comes first, then bugs, then what unblocks the most, then small before
large. What looks like a duplicate is saved on hold with a question, never merged or dropped.

**Better use of screenshots**, OK'd by the owner on 2026-12-29. He wants to catch more before he sees
it, then less usage, then speed:

1. Biryani checks the screens. Works: 36 seconds on GitHub for 114 views, instead of 4.5 minutes.
2. The reviewer gets only new and changed pictures, lookalikes grouped, before and after, at most 20.
   Works. The first review with them opened 7 of 20 pictures. Since it has to write a line about
   each, it opens all of them. In Scheddy's last eight versions about 50 pictures changed each time, and about 20 after grouping.
3. `review_criteria` per project: what the owner notices, such as sizes, contrast and stray boxes. What
   looks off at first glance goes back, with the picture, what's wrong and what good looks like.
   Built, see above.
4. Replayed on 2026-12-30, on what he found himself. The huge button: caught. The stray box and the
   uneven panels: noticed, but let pass as minor. Green windows he liked: passed, no false alarm.
   The review after that asks for a yes or no per criterion. With all six criteria it sent back every
   change he liked at least once, so only the three you can point at send something back.

What's next, in three releases, is in [VISUAL-REVIEW.md](VISUAL-REVIEW.md).

Open: which kinds of projects Biryani is for. The screenshots only suit apps that run in a browser. The
second project will show what else is needed.

After that:

1. **First real playtest**: Start on
   [Scheddy #44](https://github.com/kirktobridge/scheddy/issues/44), once its backlog
   is empty. Check that everything worked, and fix what didn't.
2. **A setup command and a second project.** The real test of "reusable". Project not
   picked yet. The command can use `sync-files.py`, which works on any folder.
3. **Improve the interview from real use.** It's the idea-to-backlog pipeline. If it holds
   up, Biryani probably replaces the owner's older Consultant project.
4. **[The brain](BRAIN.md)**: share usage between projects. Only matters with two.

**A website for the docs and the map**, asked for by the owner on 2026-12-31: online since then. It
updates after a merge, and a page that is newer than the current release says so. The
docs are grouped by what a reader needs, after [Diátaxis](https://diataxis.fr/). The rebuild after a
Release hasn't been seen yet. Starlight was considered and can wait until there
are 15 to 20 pages, or a need for search.

Parked: a [private live view](BRAIN.md), and a daily check-in that books feedback time.

## Decided, and why

- **A usage cutoff (`max_usage`, 80% since 2026-12-30), no reserved hours.** Leaves room for the owner's own use of Claude.
- **Runs go back to back.** The home server's timer only restarts things after a
  pause, a failure or an idle spell.
- **No GitHub timer.** It missed about three in four starts, so the home server is the only
  one. The price: if the server is off or its key stops working, nothing restarts a project
  and nobody is told. A simple alert could fix that.
- **How often runs start is a Biryani setting, not a server setting.** The server follows
  `v1`, not `main`, because whatever it fetches runs on his own machine.
- **Feedback is optional per item.** Only items marked `ask` get a UAT.
- **UAT and playtest are separate.** UAT asks if one feature was built right. A playtest
  is for ideas about the whole app.
- **UAT cases are only what a machine can't judge.** The rest must be automatic checks.
- **A playtest waits for Start.** Refreshing it after every change wasted usage, and the
  app must hold still while he tests.
- **Interviews happen in a live chat, not on GitHub.** They need fast back and forth;
  building doesn't. Clear, small things use the form. The style borrows from Consultant's
  triage, Matt Pocock's "grilling" skill and example mapping, but stops as soon as a
  builder wouldn't have to guess.
- **Feedback chats start from a link in the issue, and a script ends them.** One link per case and one
  for the whole issue, because some feedback fits no single case. Playtests don't have them yet.
- **Ideas he didn't ask for wait for his OK.** So the loop can't invent its own work.
- **Projects point at `v1`, and only Release moves it.** They stay up to date, and a
  half-finished change still can't reach them.
- **Moving `v1` never needs a change to a project's workflow files.** Anything that does
  is `v2`, because GitHub would refuse to start the run and nobody would be told.
- **Release looks at the real projects, not only at the copies here.** Copies get old.
- **Updates go straight to a project's `main`.** A plain script writes them, and pressing
  Release was the OK. Claude's own changes to those files still wait for the owner.
- **A script names a chat's branch, and scripts on GitHub check it.** Chats are given another
  branch name and a rule to stick to it, so one followed that and its change waited for
  nothing ([Scheddy #83](https://github.com/kirktobridge/scheddy/pull/83)). The name stays
  meaningful instead of merging whatever only touches the backlog.
- **Feedback counts as sorted only when a script saw it saved.** Claude's own comment used to be
  enough, and it once said "recorded" while its push had been refused. Now a script pushes, replies
  and leaves a mark, and the `triaged` label depends on that.
- **One script puts everything on `main`, and GitHub's refusal is the lock.** A push only works if
  `main` didn't move. GitHub's own waiting line (a concurrency group) drops the job that waited
  longest, and restarting a pull request's checks tests the old version again, so neither would do.
- **The backlog becomes one file per item.** Merging one table by item can't see that two items
  belong together, or hand out numbers. This replaces the earlier choice to keep one table.
- **A fresh Claude fixes what a review sends back, not the one that built it.** It fixed all 13 in one
  round so far. Keeping the builder's whole conversation would put it in public and cost more to reread.
- **The loop never edits workflow files.** That would take a stronger key. It opens one
  issue instead.
- **Claude judges whether the map and the docs are still right, scripts only ask.** Checks on what they say
  would need upkeep themselves. A review leaves a stamp for each, with a reason, in the commit, a hook
  asks for it before a push, and GitHub checks again. Everything counts as machinery except a
  short list, so something new can't be forgotten. One review covers both, because a second one would
  have to work out the same change again.
