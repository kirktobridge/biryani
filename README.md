# Biryani

A development loop you can add to any project. You bring ideas and feedback. Claude
takes items from the project's backlog, builds them, has a second Claude review them,
merges what passes, and comes back to you with a short Q&A when it needs you.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/loop-dark.svg">
  <img alt="The development loop: ideas go through a check into a backlog, an automatic loop builds and merges them, and feedback becomes new items." src="docs/loop-light.svg">
</picture>

**Status:** extracted from [Scheddy](https://github.com/kirktobridge/scheddy), the
first project to run on it.

## The docs

**[Read them as a website](https://kirktobridge.github.io/biryani/)**, or here:

**Get started**

- [Add Biryani to a project](docs/get-started/add-to-a-project.md): what you need, and the steps

**How to**

- [Give ideas and feedback](docs/how-to/give-feedback.md): your part in it
- [Change the limits, or pause a project](docs/how-to/change-limits.md): one file for every project
- [Set up the timer](docs/how-to/set-up-the-timer.md): what starts the runs, on a home server
- [Release, and go back](docs/how-to/release.md): when a change here reaches your projects

**Look up**

- [Project settings](docs/look-up/project-settings.md): everything in `.github/biryani.json`
- [Limits and names](docs/look-up/limits-and-names.md): when it stops, and what it expects to find
- [What Claude is told](docs/look-up/prompts.md): every prompt and instruction, and where to change it

**Understand**

- [The map](https://kirktobridge.github.io/biryani/map/): the picture above, but you can click into every step
- [What a run does](docs/understand/what-a-run-does.md): what it picks, and who checks it
- [How the backlog works](docs/understand/backlog.md): one file per item, and how changes get in
- [How screens are checked](docs/understand/checking-screens.md): the pictures the reviewer gets
- [How updates reach projects](docs/understand/updates.md): what changes by itself, and what never does

**Where it's going**

- [Roadmap](docs/where-its-going/ROADMAP.md): the goal, what is next, and what was decided
- [The brain](docs/where-its-going/BRAIN.md): sharing your Claude usage across projects (a plan)
- [The visual review](docs/where-its-going/VISUAL-REVIEW.md): judging how an app looks (a plan)
