# Biryani

A reusable development loop: Claude works through a project's backlog unattended, and
the owner spends his time on ideas, feedback and product vision. Read these before
changing anything:

- [docs/ROADMAP.md](docs/ROADMAP.md): goals, what's proven, what's next, decisions made
- [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md): what each part does, with the diagram
- [docs/BRAIN.md](docs/BRAIN.md): sharing Claude usage across projects (a plan)

## Working with the owner

- He isn't from a traditional software background. Use plain words, say what a change
  means for him, and be clear about what was tested for real and what wasn't.
- He merges the pull requests on Biryani. Don't push to `main`.
- He cares about not wasting Claude usage. If a script can do it, don't use Claude.

## Where things are

- `.github/workflows/build.yml` and `review.yml`: the shared workflows projects call
- `scripts/`: the logic. `decide.sh` picks what a run does
- `plugins/loop/`: the `loop:interview`, `loop:backlog` and `loop:ship` instructions Claude follows.
  Raise the version in `plugin.json` when they change
- `templates/`: what a new project copies
- `policy.json`: limits, read live from `main` by every project

## Checks

- `python3 tests/test_scripts.py` runs every script against a stand-in for GitHub. Add
  cases for what you change.
- `python3 docs/loop_diagram.py` redraws the diagram. Commit the SVGs, and look at them.
  A box is only "working" once it has been seen for real.

## Gotchas

- **Merge pull requests here with a merge commit, not squash.** Until `v1` exists,
  projects point at an exact commit, and squashing would leave that commit off `main`.
- **A change here reaches a project only when its version is updated**, in both
  `build-next.yml` and `pr.yml`. `policy.json` is the exception.
- Everything is public: repos, issues and run logs. No keys, real calendar data or
  personal details in any of them.
- The action hides Claude's output in the run log. To debug, compare the step times,
  number of turns and leftover processes.
- Never leave a server running at the end of a script. Claude waits for it.
- The model a run uses depends on the Claude Code version inside the action, so runs
  can be a model behind.
