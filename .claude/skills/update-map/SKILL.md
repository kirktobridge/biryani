---
name: update-map
description: Review the process map in docs/map and the pages in docs/ against a change to Biryani, update what is no longer true, and stamp the result. Use before pushing changes to workflows, scripts, skills, templates or settings, when a push is stopped because the map or the docs weren't reviewed, or when a box's status changes.
---

# Update the map and the docs

The map (`docs/map/index.html`) shows the owner how Biryani works, so he can judge the
process without reading code. The pages in `docs/` say the same in more detail, for him and for
Claude. Both are only useful if they can be trusted.

## 1. Did the process change?

Look at `git diff origin/main...HEAD`, plus what isn't committed yet. Then read the parts of
`docs/map/map.js` that describe those files: each diagram has a `file`, and a step can name
its own at the end. Search for the file names, but think further than that. Something new has
no box yet, and one change can touch several diagrams.

Ask one question: **would someone reading the map now get the wrong idea?**

| Changes the map | Doesn't |
|---|---|
| A step, decision or outcome is added, removed or moved | The same step, done another way |
| Someone else does it now: a script, Claude or the owner | Refactoring, wording of logs, fixes that make a step do what the map already says |
| What the owner sees, gets asked or has to do | Tests, error handling, edge cases |
| A limit or name that's written on the map | One that isn't |

If nothing changed, go to step 4 for the docs. That's a normal outcome. Don't add detail to have
something to show for it.

## 2. Change it

- **Process steps, not code.** One step is something the owner would recognize as a step.
  Functions, flags and file names stay out, unless he has to use them.
- **Plain words**, short enough for the shape. What needs a sentence goes in the tooltip.
- **The right shape and color:** a diamond asks a question and labels its answers. Color
  says who does it. The top of `map.js` explains the format.
- About a dozen steps per diagram at most. If one gets fuller, merge steps.
- Remove what's gone. A new box on the main map also needs a place in `SPOT`, a group in
  `GROUPS`, and a status.
- **Statuses** are in `docs/map/status.js`: "built" or "planned". Whether something has been seen
  working isn't on the map. That's in `NOT-SEEN-YET.md`: add a line if this change needs one.
- Run `node docs/map/export.js` and commit the SVGs. The README's picture is an export of the
  map, so there is nothing to draw there.

## 3. Look at it

Run `node tests/test_map.js`. If you can use a browser, also open `docs/map/index.html`,
take a screenshot of each part you changed, and look at it: text that doesn't fit, arrows
through boxes, labels on top of each other. `#` and a box's id opens that box, such as
`index.html#review`. If you couldn't look, say so.

## 4. Are the docs still true?

Use the same diff. Search `docs/` and `README.md` for what changed: file names, setting names,
numbers, and the words the owner sees. The table in `CLAUDE.md` says which page covers what. Read
the parts you find, not everything.

Ask: **does a page now say something that isn't true, or leave out something its reader needs?**

- A new setting, limit, step or thing the owner has to do nearly always needs a line. A fix that
  makes something work as described doesn't.
- **Change the page that already covers it.** Each thing is said on one page, and others link to it.
  Correct or remove what's there before you add to it.
- A new page is rare. It goes in the folder of its group, with a line in the README. "Writing docs"
  in `CLAUDE.md` has the rest.
- Plain words, for someone who doesn't read code. Don't polish what is still true.
- `docs/where-its-going/` is about plans and what was decided. Only touch it if this change is
  about one of those.

## 5. Stamp both

Put two lines in the message of the commit that has the change, one for each:

- `Map: updated, a script now merges main before Claude starts`
- `Map: no change, only the wording of a log message`
- `Docs: updated, the new limit is in Limits and names`
- `Docs: no change, no page mentions how the log is worded`

The owner reads those lines to decide whether he agrees, so give the real reason in words he'd
use. Already committed? Add an empty commit: `git commit --allow-empty -m "docs: review the
map and docs" -m "Map: no change, ..." -m "Docs: no change, ..."`. A stamp covers its own commit and the ones before it. If
machinery changes after it, review again.

`python3 .claude/skills/update-map/map-check.py` says whether anything is still open. Commit
and push in separate commands.

Never stamp without having done steps 1 and 4, not even to get a push through.
