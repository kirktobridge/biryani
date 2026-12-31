# How the backlog works

## One file per item

Every item is a file of its own in `docs/backlog/`, and [backlog.py](../../scripts/backlog.py) writes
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
| **Something shipped that a plan was written before** | If the item depends on it, the builder is told to check the plan against it first ([backlog.py](../../scripts/backlog.py) `reread`) |
| **Someone merges by hand** | The next run tidies up. If the backlog doesn't add up, runs fail and say why, and after two you get an issue |

What can still slip through: a dependency that nobody wrote down, and a lookalike that Claude
doesn't recognize.

**Going back to an older version of Biryani:** v1.7 to v1.15 only keep one file per item if
`.github/biryani.json` has `"backlog": "files"`. Without it, they turn the files back into one table.
So Scheddy still has that line, and this version ignores it. Anything older than v1.7 can't read the files.

## Backlog changes from a chat

The loop only picks up a chat's change under an `auto/idea-…` name. Nobody has to remember
that:

| Step | What it does | Depends on Claude? |
|---|---|---|
| The chat link and CLAUDE.md | Allow the branch, and point to the script | Yes |
| [save-idea.sh](../../scripts/save-idea.sh) | Makes the name, refuses anything but the backlog and plans, puts it on the newest `main`, opens the pull request | Only on running it |
| [check-name.sh](../../scripts/check-name.sh), on each pull request | A backlog change under another name fails, and is assigned to you | No |
| [find-strays.sh](../../scripts/find-strays.sh), at the start of each run | Backlog changes on a branch without a pull request, an hour old or more: you get one issue | No |

- The last two only tell you. They merge nothing, because you may not have OK'd it.
- **To hold a change back**, make its pull request a draft. When you mark it as ready, the
  next run has it reviewed.
- What a chat never sent to GitHub, nothing can find.
- **After a chat about a UAT or a question**, [finish-talk.sh](../../scripts/finish-talk.sh) comments,
  adds the `triaged` label and closes the issue. It first checks that the pull request is really
  there. If it isn't, the issue stays open and your feedback still counts.
