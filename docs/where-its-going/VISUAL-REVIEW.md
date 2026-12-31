# The visual review: what's next

A plan, agreed with the owner on 2026-12-30. What works today is in
[How screens are checked](../understand/checking-screens.md). He wants to catch more before he sees it, then
less usage, then speed.

## The process we're aiming for

| # | Step | Who |
|---|---|---|
| 1 | Define the screens to check, and the criteria for how they should look | Claude adds screens, the criteria are the owner's |
| 2 | Build the change | Claude |
| 3 | Open every screen in the new version, check it, take its picture | Script |
| 4 | Open **the same list** in the old version and take those pictures | Script |
| 5 | Measure what is wrong in any app, and keep only what's new | Script |
| 6 | Compare the pictures, and drop what looks the same | Script |
| 7 | Show repeated changes once, before and after | Script |
| 8 | Say for each picture which criteria are broken, where, and whether that was so before | Claude |
| 9 | Decide by fixed rules: send back, note or pass | Script |
| 10 | Fix it and start again at 3, at most twice for looks | A fresh Claude |
| 11 | Merge it, and put what's left on the playtest list | Script |
| 12 | Judge what only a person can | The owner |

## To build, in three releases

**First** (built on 2026-12-30, see [how it went](#the-first-release-tried-on-past-changes))

- **The same list in both versions.** Today `main`'s list is opened in the old version, so a renamed
  view has no "before" ([Scheddy #186](https://github.com/kirktobridge/scheddy/pull/186)), and a flaw on a
  new view gets the answer "unknown" and never goes back. Open the pull request's list in both. If a
  view's steps don't work in the old version, use `main`'s view with that name. If there is none, the
  change made that screen, so every flaw on it is new. Watch out: a view whose steps fail halfway
  still leaves a picture. Try it on #186 and some older items first.
- **The builder runs the comparison itself**, before it opens the pull request. A minute of script
  time against 6 to 26 minutes for a round, plus a fix and a review.
- **Keep score.** A script counts, from the reviews already on GitHub, what was sent back and what the
  owner found after a review had passed it. Sorting his feedback has to mark the second kind. No
  extra file to maintain.
- **Warn when screen code changed but no picture did.** A script, not Claude.

**Second**

- **The owner's finds as test cases**, replayed before the instructions change, counting misses and
  false alarms. The runner lives here, the list in the project: which version, and what was wrong.
- **Judge flaws against the plan** (built on 2026-12-31). After it listed the flaws, the Claude that looks
  at the pictures reads the plan and says for each whether it still is one. The owner chose this over
  exact quotes that a script checks: one instruction is enough.

**Third**, with what the score says

- In round two, judge only pictures that differ from round one, and keep the other verdicts.
- Try a cheaper model for step 8, on the test cases.
- A script finds views that always change together, and Claude merges them as a backlog item. The
  owner has no time for this, so it must not need him.

No project workflow file may have to change for any of it.

## Decided, and why

- **No standards with numbers**, such as button sizes or panel widths. The app changes, and nobody
  should have to maintain them. Only what is wrong in any app gets measured.
- **Only what the change caused goes back.** Listing older flaws would flood him: up to 28 per review.
- **One needless round in five is acceptable**, and two rounds about looks per item.
- **Only criteria you can point at send something back.** With all six, every change he liked was sent
  back at least once.
- **No scores out of ten, no voting reviewers, no Claude clicking through the live app.**
- **Asking for more strictness doesn't work.** In [one study](https://arxiv.org/html/2611.10234v1) a recent
  Claude flagged 62% of real screens that had nothing wrong. Anthropic saw a reviewer
  [talk itself out of real issues](https://www.anthropic.com/engineering/harness-design-long-running-apps),
  as ours did. So Claude says what is true, and a script decides.

## Test cases so far

Versions of Scheddy: the merge commit, compared with the one before it on `main`.

| Merge | What | Should |
|---|---|---|
| `dda6494` | The "Mobile layout" button is huge on a phone | go back |
| `75caa15` | The new Leave balance panel is too wide | go back |
| `c8581a5` | A second box around the first day of a picked trip. It was there before this change, so an earlier one caused it | pass |
| `7ba9d20`, `60d5351`, `5c13088` | Green windows, color wheel, free-hours shading: all "Good" | pass |
| `3654dbc`, `02e0de8`, `ccab379`, `a0b5c6c`, `9672f5d`, `700836b` | Six more he called "Good" | pass |

With v1.15's instructions: the three flaws went back, and 11 of 12 runs on the last six passed. It
varies from run to run, so run each case at least twice.

**How they were replayed:** build both versions, take both sets of pictures with a fixed date, run
`compare.cjs`, then give a copy of the project with `screenshots/` in it to `claude -p`, with the prompt
and the JSON schema of the "Look at what changed" step in `review.yml` and only Read and Glob
allowed. The prompt is in `prompts/look.md` now: `NUMBERED='1. ...' scripts/prompt.py look` prints it
the way a run gets it. Put the answer through `judge-looks.sh`. About $0.10 to $0.75 per run. Versions before
`650c6b4` have their own loop in `scripts/screenshots.cjs` instead of `screens.cjs`.

`probe.cjs` was tested by breaking the 131 views on purpose: it found 42 of 44 cut-off texts, 43 of 43
buttons out of reach and 29 of 42 overlaps, with no false alarm on `main`.

## The first release, tried on past changes

On 2026-12-30, on throwaway copies of Scheddy.

**The same list.** With nine changes from after the views got their list, and seven older ones whose
views were put in today's format:

| What | Result |
|---|---|
| Renamed views in #186 | Both have a "before" now |
| Views a change added, such as a Settings panel or a sort order | Nearly all have a "before", because the page existed already |
| The color wheel, and "Desktop layout" on a phone | A new screen, because the button to get there doesn't exist in the old version |
| Screen code changed, no picture did | Said so once, on a cleanup nobody was meant to notice (`cda1ab9`) |

Views that a change adds are listed first, or they'd fall out of the 20 when a change touches everything.

**The look.** With only the same list and v1.15's question, the wide panel was noticed in 4 of 4 runs and
let pass in 4 of 4: "it was like that before", because the panels next to it were just as wide. So Claude
now also says whether that very part was there before, and the script decides.

| With the final instructions | Runs | Sent back |
|---|---|---|
| Wide Leave balance panel (`75caa15`) | 4 | 4 |
| Huge "Mobile layout" button (`dda6494`) | 2 | 2 |
| Color wheel with a field made far too tall, on purpose | 1 | 1 |
| Color wheel as he liked it (`60d5351`) | 2 | 1: the color you're editing isn't marked |
| `700836b`, `02e0de8`, `ccab379` and #186, all liked | 8 | 0 |
| The stray box (`c8581a5`) | 2 | 0, and rightly so: it was there before |

Not repeated with these instructions: `7ba9d20`, `5c13088`, `3654dbc`, `a0b5c6c`, `9672f5d`.

## Judging flaws against the plan, tried on past changes

On 2026-12-31. Scheddy #198 went back twice for dashed outlines that its plan asks for.

| With the final instructions | Runs | Result |
|---|---|---|
| The outlines in #198 | 3 | Noted each time. One run sent the change back for something else, the outline around "Holds" |
| Wide Leave balance panel (`75caa15`) | 3 | Sent back each time |
| Huge "Mobile layout" button (`dda6494`) | 3 | The button itself was sent back once and noted twice: its plan wants it "big enough to tap without zooming" |
| `700836b`, `ccab379`, both liked | 2 | Passed |

What didn't work: telling Claude to leave a flaw out if the plan wants it. It then left out more than
that, without a word: the wide panel went back in only 2 of 5 runs.

## What it costs today

| | |
|---|---|
| Browser check on GitHub, both versions | about 2 minutes for 135 views |
| Looking at the pictures, #186 | $0.35, two pictures |
| Reviewing the code, #186 | $0.45 |
| The whole review of a similar item before v1.15 | $0.30 |
