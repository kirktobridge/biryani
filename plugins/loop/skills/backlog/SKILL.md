---
name: backlog
description: Capture, triage, and groom backlog items. Use when the user shares an idea ("idea:", "add to the backlog"), gives playtest feedback, asks what to do next, or asks to groom/reprioritize the backlog.
---

# Backlog

`docs/BACKLOG.md` is the whole state: an **Open** table in build order, and a
**Done** table. Biryani's scripts read it, so keep both headings, the columns and
their order exactly as they are, and never put a `|` inside a cell. A script checks the
format before anything is reviewed or saved, and sends it back if it's off. Run the
project's tests after editing it.

## One file per item

If `docs/backlog/ORDER.md` exists, the project keeps one file per item. Then `docs/BACKLOG.md`
is written by a script: read it, never change it. Change the files instead, and read
"row", "cell" and "column" below as the file and the lines of its header.

```markdown
---
id: new-calendar-rows
title: Calendar table: shaded rows and a highlight under the mouse
status: open
type: fix
size: S
plan: [Plan](plans/calendar-rows.md)
feedback: ask
depends_on: B-79, new-table-colors
needs_you: Which gray? Options: light (recommended); dark
---

Anything a person should know. Scripts never read this part.
```

- **A new item is `docs/backlog/new-SOME-WORDS.md`**, with that name as its `id`. Never pick
  a number. A script gives it one when it lands, and changes the name everywhere. Name a
  new plan after what it's about: `docs/plans/calendar-rows.md`, without a number.
- **Leave out what doesn't apply.** Needed: `id`, `title`, `status` and `size`. The only other
  lines allowed are the ones above, and `finished` and `reason`. No `|` anywhere in it.
- **`type: fix`** is for something broken. Leave it out otherwise.
- **`depends_on` is what must be finished first**, because this one can't be built or
  wouldn't make sense without it. Go through the open items and write down every one. A
  script then keeps the order right, and nothing notices a dependency you leave out. Say in
  the text below the header why.
- **Never delete a file.** Finished: `status: done`. Dropped: `status: dropped`, and why under
  `reason`. A script fills in the dates.
- **Before you drop something, look for open items that depend on it.** Ask the user what
  happens to those. If they aren't here, leave the others alone: a script asks.
- **The order:** the items in `docs/backlog/ORDER.md` come first, from top to bottom. That is
  the user's own order, so only change it when they say what should come first. The one
  exception is something broken that they want fixed soon: put it on top. A script ranks the
  rest: fixes, then what most others wait for, then small before large.

## Adding ideas or feedback

If the user is here and the idea is big or vague, use the interview skill
(`../interview/SKILL.md`) instead.

1. **Split it up.** One item per thing that can ship by itself.
2. **Check for overlap** with open and done items, by meaning and not by keyword. Extend an
   open item rather than adding a near-duplicate. Something broken in a done item is a new
   item. If it may be the same as another one and the user isn't here, don't merge or drop
   either: add it, and ask under **Needs you**, naming the other item.
3. **Write the title as the outcome** for the user, in about ten words, clear
   enough to build from without the original conversation. Next free `B-nn` ID;
   IDs are never reused.
4. **Size it** S, M or L, and **place it** in the order: broken things first,
   then what the user cared most about, then small before large.
5. **Write a plan only if it needs one**: the title can't carry the detail, or
   there's a real design choice. Then add `docs/plans/plan-N-<slug>.md` covering
   the goal, the approach and what's out of scope. Keep the user's own words
   where they say what they want.
6. **Check the idea before it can be built.** Work through one real example from
   the user's life, who it helps, and what it could make worse (for instance, a
   rule that is right on paper but blocks days they really have off). If the user
   is here, talk it through and get their OK. If they aren't, or the idea came
   from Claude or a reviewer rather than from them, put "OK to build?" with the
   example and the risk under **Needs you**. A plain bug they reported needs no OK.
   If it needs a package or command that isn't allowed under `commands` in
   `.github/biryani.json`, say that under **Needs you** too.
7. **Decide on feedback now**, not at build time. Put `ask` under **Feedback** when
   how it feels matters: a new view or flow, or anything sized L. Leave it blank
   for fixes and small tweaks. An `ask` item still ships; the user then gets a short
   UAT with what only they can judge, while other work carries on. If a new item builds on one that is
   waiting for feedback, say so under **Needs you**.
8. If something can't be built until the user decides, put the question in
   **Needs you**, in plain words with a real example. When the likely answers are
   short, end it with them: `Options: first; second (recommended); third`. They
   become tick boxes for the user, who is asked as soon as it merges. Clear the cell once it's answered,
   or drop the item if the answer is no.

## Saving a change made in a chat

A change to the backlog by itself, such as a new idea or an answer to a question, is saved
with `../../../../scripts/save-idea.sh` (from this file), as step 5 of the interview skill
says. Never pick the branch name yourself: the loop doesn't see other names. In an
unattended run, save it the way that run's instructions say instead.

## Finishing or dropping an item

With one file per item, set its `status` as described above. Otherwise, move its row to **Done** with `✅ YYYY-MM-DD`, or `✂️ reason` if dropped.

## Answering "what's next?"

The top open row with nothing under "Needs you".
