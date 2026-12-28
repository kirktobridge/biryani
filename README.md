# Biryani

A development loop you can add to any project. You bring ideas and feedback. Claude
takes items from the project's backlog, builds them, has a second Claude review them,
merges what passes, and comes back to you with a short Q&A when it needs you.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/loop-dark.svg">
  <img alt="The development loop: ideas go through a check into a backlog, an automatic loop builds and merges them, and feedback becomes new items." src="docs/loop-light.svg">
</picture>

- [How it works](docs/HOW-IT-WORKS.md): what each part does, and your part in it
- [The brain](docs/BRAIN.md): where sharing your Claude usage across projects is heading
- [Roadmap](docs/ROADMAP.md): what is proven, what is next, and what was decided

**Status:** extracted from [Scheddy](https://github.com/kirktobridge/scheddy), the
first project to run on it.

## One place for the limits

[policy.json](policy.json) is read live by every project, so a change on `main` counts
from the next run on, without updating any project:

| Setting | What it does |
|---|---|
| `max_usage` | Skip a turn once this percentage of the 5-hour or weekly Claude limit is used |
| `back_to_back` | Start the next run right away while there is work |
| `paused` | Stop everything except runs you start by hand |

Set them at the top for all projects, or under `projects` for one:

```json
{
  "max_usage": 70,
  "projects": {
    "kirktobridge/scheddy": { "max_usage": 50 },
    "kirktobridge/another": { "paused": true }
  }
}
```

## Add it to a project

1. Install the [Claude GitHub App](https://github.com/apps/claude) on the repo.
2. Run `claude setup-token` and save the result as a repository secret named
   `CLAUDE_CODE_OAUTH_TOKEN`. Don't paste it anywhere else.
3. Copy everything in [templates/](templates) into the repo. Adjust `biryani.json` and
   the `checks` job in `pr.yml` to how your project is installed, tested and built. The
   first run adds the issue types and Biryani's part of CLAUDE.md.
4. Create an issue label named `feedback`, so the feedback form works.
5. Add your first items to `docs/BACKLOG.md`, merge it all to `main`, and start
   **Build next backlog item** from the Actions tab.
6. Here in Biryani, add the project to [policy.json](policy.json), and copy its two workflow
   files to `compat/v1/<project>/`. Release checks both before it moves `v1`.

What goes in `.github/biryani.json`:

| Setting | What it is |
|---|---|
| `name` | What to call the project. Blank means the repo's name |
| `auto_update` | `true` keeps the issue types and Biryani's part of CLAUDE.md up to date. Otherwise you only get an issue when they're behind |
| `node` | Node version to install. Leave it out for other languages |
| `setup` | Commands that install what the project needs |
| `commands` | Commands Claude may run by itself. Include your tests and, if you can, one that drives the app in a headless browser: the more it can check, the less is left for you |
| `always_block` | Changes the reviewer must never let through |
| `site` | Address of the live app, for UAT and playtest issues |
| `live_workflow` | Workflow file that publishes the app, started after each merge |
| `feedback_note` | Reminder shown wherever you're asked for feedback |

## Versions

Projects point at `@v1`. The workflows, scripts and Claude's instructions all come from
there, and only `policy.json` is read live. The **Release** button moves `v1` to what is
on `main`, or back to an earlier release, and refuses if a project would stop running.
[How that works](docs/HOW-IT-WORKS.md#versions-and-updates).

