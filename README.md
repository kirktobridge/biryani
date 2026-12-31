# Biryani

A development loop you can add to any project. You bring ideas and feedback. Claude
takes items from the project's backlog, builds them, has a second Claude review them,
merges what passes, and comes back to you with a short Q&A when it needs you.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/loop-dark.svg">
  <img alt="The development loop: ideas go through a check into a backlog, an automatic loop builds and merges them, and feedback becomes new items." src="docs/loop-light.svg">
</picture>

**[Read this as a website](https://kirktobridge.github.io/biryani/)**, with all the docs and the map.

- [The map](https://kirktobridge.github.io/biryani/map/): the same picture, but you can click
  into every step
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
| `every` | Minutes between starts by [the timer](#the-timer), 5 or more. Without it, the timer leaves the project alone |

Set them at the top for all projects, or under `projects` for one:

```json
{
  "max_usage": 70,
  "projects": {
    "kirktobridge/scheddy": { "every": 30, "max_usage": 50 },
    "kirktobridge/another": { "paused": true }
  }
}
```

To change one by hand, open [policy.json](policy.json) on GitHub, press the pencil, change
the number, and commit it straight to `main`. It counts within about five minutes, without a
release. A `max_usage` that isn't a number from 1 to 100 counts as 70.

## Requirements

- **GitHub:** the project is a repo there, with `main` as its default branch, and Actions on.
- **A Claude subscription.** The loop runs on it.
- **The [Claude GitHub App](https://github.com/apps/claude)** on the project's repo.
- **Claude Code in the cloud, connected to your GitHub.** "Talk through an idea" opens a
  chat at [claude.ai/code](https://claude.ai/code) with both the project and Biryani in it, and
  the chat saves the idea to GitHub. [Connect your account](https://claude.ai/connect-github)
  and check that you can pick the project's repo there. The rest of the loop, and the
  feedback form, work without this.
- **Something that is always on**, such as a home server, for [the timer](#the-timer).

## Add it to a project

1. Install the [Claude GitHub App](https://github.com/apps/claude) on the repo.
2. Run `claude setup-token` and save the result as a repository secret named
   `CLAUDE_CODE_OAUTH_TOKEN`. Don't paste it anywhere else.
3. Copy everything in [templates/](templates) into the repo. Adjust `biryani.json` and
   the `checks` job in `pr.yml` to how your project is installed, tested and built. The
   first run adds the issue types and Biryani's part of CLAUDE.md.
4. Create an issue label named `feedback`, so the feedback form works.
5. Merge it all to `main`. Then add your first items by talking an idea through in a chat, or
   by hand as files in `docs/backlog/` ([the format](plugins/loop/skills/backlog/SKILL.md)). Start
   **Build next backlog item** from the Actions tab. If you already have a `docs/BACKLOG.md` table in
   Biryani's format, keep it and leave out both backlog files: the first run converts it.
6. Here in Biryani, add the project to [policy.json](policy.json), and copy its two workflow
   files to `compat/v1/<project>/`. Release checks both before it moves `v1`.
7. To have the timer start it, give it an `every` in `policy.json`, and give the timer's
   key access to it.

What goes in `.github/biryani.json`:

| Setting | What it is |
|---|---|
| `name` | What to call the project. Blank means the repo's name |
| `auto_update` | `true` keeps the issue types and Biryani's part of CLAUDE.md up to date. Otherwise you only get an issue when they're behind |
| `node` | Node version to install. Leave it out for other languages |
| `setup` | Commands that install what the project needs |
| `commands` | Commands Claude may run by itself. Include your tests and, if you can, one that drives the app in a headless browser: the more it can check, the less is left for you |
| `checks` | The commands that the `checks` job in `pr.yml` runs, after `setup`. If `main` changes before a pull request is merged, Biryani runs them again on both together. Keep the two the same |
| `screens` | The file that lists the views to check in a browser. Biryani then keeps [the script that checks them](docs/HOW-IT-WORKS.md#checking-the-screens) in your project. Leave it out if you don't use that |
| `always_block` | Changes the reviewer must never let through |
| `review_criteria` | How the app has to look, one sentence each. A change that breaks one goes back, so only list what you can point at, such as "Buttons are a normal size for what they do" |
| `review_notes` | The same, for matters of taste, such as "Labels are short and plain". What breaks one is only noted under the review |
| `site` | Address of the live app, for UAT and playtest issues |
| `live_workflow` | Workflow file that publishes the app, started after each merge |
| `feedback_note` | Reminder shown wherever you're asked for feedback |

## The timer

Runs go back to back while there is work. The timer gets things going again after a
pause, a failure or a quiet spell. It runs on a home server that is always on. GitHub has a
timer of its own, but that starts hours late or not at all, so nothing here uses it. If the
server is off or its key stops working, nothing restarts a project, and nobody tells you.

You set this up once, for all projects. The server needs `bash`, `curl` and `python3`.

1. **Make a key.** On GitHub: Settings → Developer settings → Fine-grained tokens. Pick
   only the projects the timer starts, and give it one permission: **Actions: Read and
   write**.
2. **Make a user** on the server just for this, without a password or admin rights. The
   timer runs code it fetches, so it shouldn't run as root.
3. **Make a folder** that belongs to that user and that nobody else can open (mode 700),
   and put [biryani-timer.sh](server/biryani-timer.sh) in it.
4. **Save the key** in the same folder, in a file named `key` with nothing else in it
   (mode 600, same user). It never goes in this repo, which is public.
5. **Try it as that user:** `bash /path/to/biryani-timer.sh --check` says what it would do,
   and starts nothing. As root, it would leave files behind that the user can't change. It
   can't tell whether the key works. The first real start shows that.
6. **Switch off** anything that started the project before, or it gets started twice.
7. **Schedule it** as that user, every 5 minutes (`*/5 * * * *`):
   `bash /path/to/biryani-timer.sh`. The first time, it starts every project at once.

On TrueNAS, put the folder on a data pool, because updates can wipe the system disk. Add
the job under System → Advanced Settings → Cron Jobs, not with `crontab`, which TrueNAS
overwrites.

It writes what it did to `timer.log` in that folder.

### Reading usage for free

Optional. Without this, each run that has work spends one tiny Claude request on finding
out how much of your plan is used. With it, the timer reads that every 5 minutes, for free. It also starts a project as soon as
there is room again after a limit, instead of at its next turn.

1. **Give the timer's key one more permission:** **Variables: Read and write**.
2. **Install Claude Code in the timer's folder**, as the timer's user, with your folder in
   place of `/path/to`:
   `cd /path/to && HOME=/path/to bash -c 'curl -fsSL https://claude.ai/install.sh | bash'`
3. **Sign in:** `HOME=/path/to /path/to/.local/bin/claude`, then `/login`, with your normal
   Claude account. A `setup-token` key can't see usage. The login stays in that folder. It can
   use your Claude account, so nobody else should be able to open the folder.
4. **Check it:** `bash /path/to/biryani-timer.sh --check` ends with both percentages.

When the login runs out, `timer.log` says so and runs go back to the tiny request. Sign in
again the same way.

After that, everything is changed here, not on the server:

- **How often:** `every` in `policy.json`. It counts within about ten minutes. Turns
  follow the clock: 30 means on the hour and the half hour.
- **What the timer does:** [scripts/timer.py](scripts/timer.py). The server fetches the
  released version each time, so a change gets there when you press Release.

Three things still need you: the key, when it expires or a project is added, the Claude
login if you use it, and the `v1` in `biryani-timer.sh`, if there is ever a `v2`.

## Versions

Projects point at `@v1`. The workflows, scripts and Claude's instructions all come from
there, and only `policy.json` is read live. The **Release** button moves `v1` to what is
on `main`, or back to an earlier release, and refuses if a project would stop running.
[How that works](docs/HOW-IT-WORKS.md#versions-and-updates).
