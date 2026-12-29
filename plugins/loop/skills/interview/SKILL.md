---
name: interview
description: Talk an idea through with the user in a live chat until an unattended builder could build it without guessing, then add it to the project's backlog. Use for "interview me about an idea", "grill me", or any idea too big or too vague for one backlog row.
---

# Interview

The user has an idea. Someone who can't ask them anything will build it. Find out what
that person needs, quickly, and write it down where they will find it.

You don't build anything here. Change only the backlog and `docs/plans/`. The backlog skill
(`../backlog/SKILL.md`) says whether that is one table or a file per item.

## 1. Read before you ask

If the user hasn't told you the idea yet, ask for it in one line, in whatever shape it's
in. Then, before any other question:

- Read the project's CLAUDE.md, its product vision if it has one, and **every row** of
  `docs/BACKLOG.md`. Compare by meaning, not by keyword. If the idea is already there,
  shipped or dropped, say so and ask what is different now.
- Look at the code the idea touches.
- **Look for answers they already gave.** A question under "Needs you" may have been
  answered on GitHub without reaching the backlog. Read the closed issues it could be in:
  `gh api "repos/OWNER/REPO/issues?labels=playtest&state=closed&per_page=20"` has ticked
  boxes in the body, and there can be comments. Never ask such a question again. Record the
  answer instead, and say that you did.
- **Look for work this would undo.** The loop keeps building while you talk. If an open item
  or an open pull request would be replaced or redone by the idea, say so right away, before
  your first question, and offer to put it on hold. On hold means "On hold: may be replaced
  by ..." in its **Needs you** cell, without a question mark, saved at once as step 5 says. It counts as soon as the script prints
  `SAVED:`: from then on, nothing that finishes that item is merged.
  Take it off hold, or drop the item, when you write the idea down.
- **Facts are your job.** Never ask what you could look up in the code, the docs or on
  the web.

If the idea is one clear thing with nothing to decide, skip the interview: play it back
in two sentences and go to step 4.

## 2. Ask in rounds

List every decision the idea needs. Drop the ones where a wrong guess wouldn't show or
would be easy to change later. Decide those yourself, and keep a list for the playback.

- **Each round asks only what can be answered now**, at most four questions. Anything
  that hangs on an answer you don't have yet waits for a later round.
- **Recommend an answer to each**, with a short reason, so agreeing takes one tap. Use
  your tool for tappable questions if you have one, with the recommended option first.
- **Start with real life, not with the feature:** when did this last bother them, what
  did they do instead, what would a good result have looked like?
- **Get a real example for every rule**, with actual numbers or dates and the right
  outcome. Then find the example that would break the rule and ask about that one. "And
  if a holiday falls in that week?" finds more than "any edge cases?".
- **Show, don't describe.** When the choice is about looks or layout, show two or three
  quick sketches or mock-ups to pick from.
- **Say when things clash:** two answers that don't fit together, or an idea that works
  against the product vision or something already built.
- **Say out loud what you're assuming** when you think they take it for granted.
- One thing per question, in plain words. No jargon and nothing technical: how to build
  it is not their problem.
- If they describe a solution, find out what problem it solves. There may be a smaller
  way.

Say what's left with each round ("two more after this"). Whenever they say something
like "you decide", stop asking, and put your picks in the playback.

**You're done** when you could build it yourself without a guess that would show. More
questions after that waste their time.

## 3. Play it back

Short enough to read on a phone:

- **What you'll get:** the outcome, in their words
- **Examples:** each rule with its example
- **Not included**
- **I decided:** what you settled without asking, so they can overrule it
- **Backlog:** the items, in order, with size, and which ones get a UAT (`ask`)

Ask for their OK, and say that it gets built without them after that. Change what they
correct and play back only that part. **Write nothing until they say yes.**

## 4. Write it down

Follow the backlog skill (`../backlog/SKILL.md`, next to this one) for rows, order and
sizes. Split it into items that are useful by themselves. Their yes is the OK that skill
asks for, so leave **Needs you** empty, unless they left something open on purpose.

**Check that the loop can build it.** It works alone on GitHub's machines and can only do
what it's allowed to. Go through the items and ask of each: does it need a new package, a
command, a key, a website, or a change to `.github/`? The loop may only run what's under
`commands` in `.github/biryani.json`, and never changes `.github/` itself. If something is
missing, tell the user what it is and what allowing it means, and offer a separate pull
request for it that they merge. Until then, say so in the first item that needs it, under
**Needs you**.

**Write down what depends on what**, if the project keeps one file per item: between the new
items, and on every open item they need. Say it in the playback too, in plain words.

Anything with rules or choices gets a plan in `docs/plans/`:

```markdown
# Plan N: <outcome>
## Goal            who it helps and when, in the user's own words where you can
## Rules           each rule with its examples: situation -> right outcome
## Not included
## Decided without asking     so a later reader knows these can change
## Approach        only what the code needs; leave the rest to the builder
```

Every example becomes a test, so make each one checkable: a starting point and one
right answer. **The repo may be public.** Swap real names, dates, employers and amounts
for made-up ones that show the same thing.

## 5. Hand it over

1. `git fetch origin main`, and make the change on top of the latest `origin/main`. Pick IDs
   and plan numbers only now, because the loop may have used some since you started. With one
   file per item you pick none: a script gives them out when it's merged.
2. Run the project's tests if the backlog has any and you can.
3. Write the commit message and the pull request's text to two files outside the project,
   then run this inside the project. TOPIC is a few plain words, such as `calendar-rows`:

   `/tmp/biryani/scripts/save-idea.sh TOPIC COMMIT_MESSAGE_FILE PULL_REQUEST_TEXT_FILE`

   It names the branch, pushes it and opens the pull request. The loop reviews it, merges it
   and starts building. **Never pick a branch name, open the pull request, merge it or push
   to `main` yourself.** If the user wants to hold it back for now, put `--draft` first: the
   loop leaves it alone until they mark the pull request as ready.
   If other items landed while you talked, it shows them and saves nothing yet. Compare them
   with the new ones by meaning. If one is the same idea, or changes what the user said yes to,
   talk that through first. If not, run it again with the `--seen` it gives you.
4. It's saved once the script prints `SAVED:` and a link. Give the user that link. If it says
   what to change, change it and run it again. If it still can't save, tell the user plainly
   that the idea exists only in this chat, and what the script said.

End with one or two sentences: what was added, and what happens next. Then ask if there
is another idea.
