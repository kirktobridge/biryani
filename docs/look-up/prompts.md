# What Claude is told

Every instruction Claude gets, and where to change it. To tune one, open the file it links to. What
is in the first four parts reaches your projects when you press [Release](../how-to/release.md).

## The prompts

One file each, in `prompts/`. The loop sends Claude one of these for each job:

| Prompt | Claude's job |
|---|---|
| [build.md](../../prompts/build.md) | Build an item from the backlog, or finish one |
| [fix.md](../../prompts/fix.md) | Fix a pull request that failed its checks or its review, or that clashes with `main` |
| [look.md](../../prompts/look.md) | Look at the pictures of what changed, and say which of the project's criteria are broken |
| [review.md](../../prompts/review.md) | Review the change itself |
| [sort-feedback.md](../../prompts/sort-feedback.md) | Turn your feedback into backlog items |
| [playtest-questions.md](../../prompts/playtest-questions.md) | Prepare the questions for a playtest |
| [compare.md](../../prompts/compare.md) | Check whether new items are the same as ones that just landed |

And these four are paragraphs that go into one of them:

| Paragraph | Goes into | When |
|---|---|---|
| [build-new.md](../../prompts/build-new.md) | `build.md` | It's a new item |
| [build-resume.md](../../prompts/build-resume.md) | `build.md` | An earlier run was cut short |
| [reread.md](../../prompts/reread.md) | `build.md` | The plan is older than something it depends on |
| [sent-back-before.md](../../prompts/sent-back-before.md) | `review.md` | An earlier review asked for changes |

- **`{{BRANCH}}` and the like are blanks.** [prompt.py](../../scripts/prompt.py) fills them in just before
  Claude starts. Move them around as you like. A new one also needs a value in the workflow, or in the
  script that uses the paragraph. Without one, the tests fail.
- **What a project adds** is in its [settings](project-settings.md): `review_criteria`, `review_notes` and
  `always_block` fill blanks in these prompts.
- **The model, how long Claude may go on, what it may do, and the form its answer has to fit** aren't here.
  They are below each prompt's step in [build.yml](../../.github/workflows/build.yml) and
  [review.yml](../../.github/workflows/review.yml), or in [settings.sh](../../scripts/settings.sh) for the jobs
  that change files. The names in such a form, like `still_a_flaw`, steer Claude too.
- **Changing the wording of `look.md`?** Replay the [test cases](../where-its-going/VISUAL-REVIEW.md#test-cases-so-far)
  first. Small changes did real harm before. The other prompts have no test cases yet.

## The skills

Longer instructions for a kind of work, whoever starts it. The prompts point to them.

| Skill | What it covers | Used by |
|---|---|---|
| [ship](../../plugins/loop/skills/ship/SKILL.md) | Building an item from plan to pull request | Runs that build or fix |
| [backlog](../../plugins/loop/skills/backlog/SKILL.md) | How items are written, sized and ordered | Runs that sort feedback, and chats |
| [interview](../../plugins/loop/skills/interview/SKILL.md) | Talking through an idea, or feedback from an issue | Chats |

## In each project's CLAUDE.md

Claude reads this file by itself, in chats and in runs that work on the project.

- [Biryani's part](../../synced/CLAUDE.md) says what to do with a new idea, and how a chat saves it.
  Biryani [keeps it up to date](../understand/updates.md).
- The rest belongs to the project.

## Sentences that scripts add

These stay in the script, next to the check they belong to.

| What Claude reads | Where it comes from |
|---|---|
| What to do about a picture that looks off | [judge-looks.sh](../../scripts/judge-looks.sh) |
| Why something went back without a full review | [review.yml](../../.github/workflows/review.yml), "Check the backlog and the UAT" |
| Why something that passed goes back after all | [merge.sh](../../scripts/merge.sh), [recheck.sh](../../scripts/recheck.sh) and [send-back.sh](../../scripts/send-back.sh) |
| The list of pictures to look at | [compare.cjs](../../synced/.github/biryani/compare.cjs) |
| What a change broke on screen | [screens.cjs](../../synced/.github/biryani/screens.cjs) |
| The headings above logs, plans, feedback and items to compare | [failed-log.sh](../../scripts/failed-log.sh), [plan-of.sh](../../scripts/plan-of.sh), [decide.sh](../../scripts/decide.sh) and [backlog.py](../../scripts/backlog.py) |
| What is wrong with a UAT or a backlog item | [check-uat.sh](../../scripts/check-uat.sh) and [backlog.py](../../scripts/backlog.py) |
| Whether something was saved, and what to do if not | [save-triage.sh](../../scripts/save-triage.sh), [save-idea.sh](../../scripts/save-idea.sh), [finish-talk.sh](../../scripts/finish-talk.sh) and [missed.sh](../../scripts/missed.sh) |
| The message a chat starts with when you tap a link in an issue | [talk-link.sh](../../scripts/talk-link.sh) |
| The message to paste into a chat that used the wrong branch name | [check-name.sh](../../scripts/check-name.sh) |
| "Reply with just: ok", to read your usage | [claude-usage.sh](../../scripts/claude-usage.sh) |

## Only for working on Biryani

Your projects never get these.

- [CLAUDE.md](../../CLAUDE.md), at the top of this repo: how to work on Biryani
- [update-map](../../.claude/skills/update-map/SKILL.md): keeping the map and these pages true
- The prompt in [map.yml](../../.github/workflows/map.yml), for when nobody did that

## Words that have to stay the same

Each of these is used in more than one place. If you change one, search the whole repo for it.

| Words | Why |
|---|---|
| `### Review: changes needed` | Scripts find earlier reviews by it, and `fix.md` tells Claude to look for "Review:" |
| `wip: unfinished fix`, `wip: end of shift` | A script starts a commit message with these, and others count them. `fix.md` mentions the first |
| `SAVED:`, `DONE:` | Scripts print these, and Claude is told that nothing is saved or finished without them |
| `Claude checked`, `Do`, `Judge`, `Only you because` | A script checks that a UAT has them |
| `B-12 \| looks \| ...`, or `works` | A script counts what reviews missed |
| `Looks:` | The builder explains an unusual choice with it, and the reviewer looks for it |
| `Look at these`, `No longer checked` | Headings in the list of pictures that Claude is told to look for |
| "Unattended runs", "Write the UAT", "Feedback from an issue" | Headings that prompts, scripts or links point to |
| The names of the files in `.feedback/` and `screenshots/` | Scripts write them, and prompts name them |
