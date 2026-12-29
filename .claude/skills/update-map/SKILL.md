---
name: update-map
description: Review the process map in docs/map against a change to Biryani, update it if the process changed, and stamp the result. Use before pushing changes to workflows, scripts, skills, templates or settings, when a push is stopped because the map wasn't reviewed, or when a box's status changes.
---

# Update the map

The map (`docs/map/index.html`) shows the owner how Biryani works, so he can judge the
process without reading code. It's only useful if he can trust it.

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

If nothing changed, go to step 4. That's a normal outcome. Don't add detail to have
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
- **Statuses** are in `docs/map/status.js`. "working" only once it has been seen for real,
  and `docs/ROADMAP.md` should agree. New things start as "built".
- `docs/loop_diagram.py` draws the simpler picture in the README. Change it too if a box on
  the main map was added, removed or renamed. Then run it, and commit the SVGs.

## 3. Look at it

Run `node tests/test_map.js`. If you can use a browser, also open `docs/map/index.html`,
take a screenshot of each part you changed, and look at it: text that doesn't fit, arrows
through boxes, labels on top of each other. `#` and a box's id opens that box, such as
`index.html#review`. If you couldn't look, say so.

## 4. Stamp it

Put one line in the message of the commit that has the change:

- `Map: updated, a script now merges main before Claude starts`
- `Map: no change, only the wording of a log message`

The owner reads that line to decide whether he agrees, so give the real reason in words he'd
use. Already committed? Add an empty commit: `git commit --allow-empty -m "docs: review the
map" -m "Map: no change, ..."`. A stamp covers its own commit and the ones before it. If
machinery changes after it, review again.

`python3 .claude/skills/update-map/map-check.py` says whether anything is still open. Commit
and push in separate commands.

Never stamp without having done step 1, not even to get a push through.
