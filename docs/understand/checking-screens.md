# How screens are checked

Off, unless a project names its list of views under `screens` in `.github/biryani.json`. Then
[a script](../../synced/.github/biryani/screens.cjs) opens every view in a headless browser, checks it,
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
views in `main`, on the same machine. [Another one](../../synced/.github/biryani/compare.cjs) compares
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
Only after that it reads the item and its plan, as they are on `main`, and says for each flaw whether it still is one.
A reviewer who may also decide what matters notices flaws and then calls them minor: that let a box
through that the owner found later.

| What | What happens |
|---|---|
| The change breaks something in `review_criteria` | It goes back, with the place and what good would look like |
| The change breaks something in `review_notes` | It's noted under the review, folded away |
| It was like that before | Nothing. This change didn't do it |
| What the plan asks for has to look that way | It's noted under the review, folded away |
| Text is newly cut off or on top of other text, or a button can't be reached | It goes back. [A script](../../synced/.github/biryani/probe.cjs) finds these in the page itself, by any app's standard, so there's no list to maintain |
| It went back for its looks twice already | It's merged, and what's left goes on your next playtest |

Both lists are in `.github/biryani.json`, where the loop can't change them. [One more script](../../scripts/pictures-seen.sh)
writes under the review how many of the pictures were really opened. It reads that from the record of
the run, not from what Claude says.

**The score.** [score.sh](../../scripts/score.sh) counts per week how many changes were reviewed, how many were
sent back for looks or for something else, and what you found after a review had passed it. For that
last part, sorting your feedback marks what a review should have caught, and so does a chat about a
UAT. You can see it in the reply. It's in the summary of each run that sorts feedback. No file to maintain, and no Claude.

A fresh Claude does the fixing, so what it needs is written down: the reviewer says where and what
good would look like, the builder explains unusual choices in a `Looks:` line in the commit message, and
[the next reviewer](../../scripts/last-review.sh) gets the earlier review.

**This only suits apps that run in a browser.** Taking the pictures and measuring the page do. Comparing
and judging them would work for any pictures. Without `screens`, the rest of the loop is the same.
