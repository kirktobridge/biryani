# Not seen yet

Built and tested, but nobody has seen these work for real. This list is for us, not part of the docs:
the docs only say what is built and what is planned. What isn't on it has been seen.

- **Built something the tests can only imitate?** Add a line: what has to happen for us to have seen it.
- **Saw one work?** Take the line out, and put the proof in the commit message: a link to the run, issue
  or pull request. "The tests pass" isn't proof, and neither is Claude saying that it worked.
- **Saw one fail?** Leave it, and add what went wrong, with a link.

## Playtests and feedback

- Being offered a playtest once nothing is left to build
- Ticking **Start** on a playtest, its Q&A, and building pausing until it's closed
- The feedback form
- Talking feedback through: the links in UATs and question issues, the chat that starts from the
  issue, and the script that marks it as sorted and closes it. He did this by hand once, on
  [Scheddy #167](https://github.com/kirktobridge/scheddy/issues/167). Whether a chat is allowed to
  label and close an issue only shows the first time
- Saving sorted feedback with a script, and sorting it again if nothing was saved. Two answers and
  a bug report got lost before that ([Scheddy #109](https://github.com/kirktobridge/scheddy/issues/109),
  [#120](https://github.com/kirktobridge/scheddy/issues/120))

## The backlog and chats

- Saving a chat's backlog change with a script, the check on its branch name, the search for
  changes that never got a pull request, and holding one back as a draft
- What happens when two backlog changes meet: the same item changed twice, or one put on hold
  while it's being built
- Comparing new items with what landed since the review, a chat's hold counting before it's merged,
  and telling the builder that a plan is older than what it depends on. Only the scripts around it
  are tested, not how well Claude recognizes the same idea
- Chats looking for earlier answers, for open work that an idea would undo, and for what the loop
  isn't allowed to do

## Runs, limits and merging

- The extra start by the home server once there is room again
- Skipping a turn when usage can't be read, and telling the owner the second time
- Stopping to ask for help after repeated failures
- Checking again when `main` moved before a merge. Tested with a real git repo that stands in for
  GitHub, four changes at a time
- Sorting out a clash with `main`: a script now merges `main` before Claude starts. Before
  that Claude was told to, but wasn't allowed to, so every clash ended up with the owner
  ([Scheddy #76](https://github.com/kirktobridge/scheddy/pull/76))

## How an app looks

- A separate look at the pictures that only says which criteria are broken, a script that decides what
  goes back, and measuring what is cut off, overlaps or can't be reached. Tried on past changes: it
  caught the stray box, the huge button and the wide panels, and sent back 1 in 12 of what he liked
- Opening the same list of screens in both versions, the builder comparing them before it opens the
  pull request, the score of the reviews, and the warning when screen code changed but no picture did.
  Tried on nine past changes: see [VISUAL-REVIEW.md](docs/where-its-going/VISUAL-REVIEW.md#the-first-release-tried-on-past-changes)
- A review with the first release of the visual review, with the builder having compared the screens itself
- The score counting something the owner found. It counts from the first feedback sorted after that release
- An item sent back for its looks, and fixed
- The look being skipped because nothing changed

## Biryani itself

- Going back with the Release button, and Release refusing a version that doesn't fit
- The one issue when a project is behind
- Claude being started on a pull request that has no stamp for [the map](docs/map) or the docs. The hook that
  stops a push was seen working on 2026-12-29

Tried on GitHub on 2026-12-28 with throwaway labels and branches: going back and forward
again with the release script, and GitHub refusing to start a run for each mismatch that
Release looks for.
