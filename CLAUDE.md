# Biryani

A reusable development loop: Claude works through a project's backlog unattended, and
the owner spends his time on ideas, feedback and product vision. Read these before
changing anything:

- [docs/ROADMAP.md](docs/ROADMAP.md): goals, what's proven, what's next, decisions made
- [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md): what each part does, with the diagram
- [docs/BRAIN.md](docs/BRAIN.md): sharing Claude usage across projects (a plan)
- [docs/VISUAL-REVIEW.md](docs/VISUAL-REVIEW.md): the next steps for judging how an app looks (a plan)

## Working with the owner

- He isn't from a traditional software background. Use plain words, say what a change
  means for him, and be clear about what was tested for real and what wasn't.
- He merges the pull requests on Biryani. Don't push to `main`.
- He cares about not wasting Claude usage. If a script can do it, don't use Claude.

## Where things are

- `.github/workflows/build.yml` and `review.yml`: the shared workflows projects call
- `scripts/`: the logic. `decide.sh` picks what a run does
- `server/`: the few lines that live on the owner's home server. They fetch and run
  `scripts/timer.py`, which starts each project's runs
- `plugins/loop/`: the `loop:interview`, `loop:backlog` and `loop:ship` instructions Claude follows.
  Raise the version in `plugin.json` when they change
- `templates/`: what a new project copies once and then owns
- `synced/`: what Biryani owns inside every project. `sync-files.py` fills it in and
  `sync.sh` runs it at the start of each run
- `compat/v1/`: the workflow files that projects on `v1` use. `check-workflows.py` compares
  them with a new version, in the tests and in `release.sh`
- `docs/map/`: the map. `map.js` is what it says, the rest is how it looks and moves
- `site/`: turns the README, `docs/` and the map into a website, with `site.yml`. A new doc shows up
  by itself. `python3 tests/test_site.py` tests it, and needs `site/requirements.txt`
- `policy.json`: limits, read live from `main` by every project

## Checks

- `python3 tests/test_scripts.py` runs every script against a stand-in for GitHub. Add
  cases for what you change.
- **The map** in `docs/map/` shows the owner how all this works, in plain steps. Changed
  anything but docs or tests? Use the `update-map` skill before you push. A hook stops the
  push otherwise, and `map.yml` checks it again on the pull request.
- `node tests/test_map.js` checks that the map draws. `node docs/map/export.js` saves it as the
  README's picture. Never edit those SVGs. The tests fail if they're behind the map.
- A box is only "working" once it has been seen for real. That's set in `docs/map/status.js`.

## Gotchas

- **Moving `v1` must never need a change to a project's workflow files:** no new
  permission, secret or required input, and nothing they fill in may go away or change
  type. GitHub refuses to start such a run, and the loop stops without a word. The tests
  catch it. Never edit `compat/v1/` to get them to pass: that change is `v2`.
- **When a project's workflow files change, copy them to `compat/v1/<project>/`.**
- **A change here reaches projects when the owner presses Release**, not when it's merged.
  `policy.json` is the exception: it counts right away. The home server follows `v1` too.
- The version number is set in one place: the `@v1` in `templates/.github/workflows/`.
- **Merge pull requests here with a merge commit, not squash.**
- Everything is public: repos, issues and run logs. No keys, real calendar data or
  personal details in any of them.
- The action hides Claude's output in the run log. To debug, compare the step times,
  number of turns and leftover processes.
- Never leave a server running at the end of a script. Claude waits for it.
- The model a run uses depends on the Claude Code version inside the action, so runs
  can be a model behind.
