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

- Measuring what is cut off, overlaps or can't be reached, and sending that back. The rest of the look
  at the pictures has been seen
- A flaw that becomes a note because the plan asks for it
- The line under a review when screen code changed but no picture did
- A picture merged after two rounds that still looked off, showing up in the next playtest's Q&A

## Biryani itself

- Claude getting its prompt from `prompts/`. The wording was compared with the old one, in every variant.
  Seen once a run has built something and a review has judged it, both after the release
- Going back with the Release button, and Release refusing a version that doesn't fit
- The one issue when a project is behind
- Claude being started on a pull request that has no stamp for [the map](docs/map) or the docs. The hook that
  stops a push was seen working on 2026-12-29

Tried on GitHub on 2026-12-28 with throwaway labels and branches: going back and forward
again with the release script, and GitHub refusing to start a run for each mismatch that
Release looks for.
