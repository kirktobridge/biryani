# Add Biryani to a project

## Requirements

- **GitHub:** the project is a repo there, with `main` as its default branch, and Actions on.
- **A Claude subscription.** The loop runs on it.
- **The [Claude GitHub App](https://github.com/apps/claude)** on the project's repo.
- **Claude Code in the cloud, connected to your GitHub.** "Talk through an idea" opens a
  chat at [claude.ai/code](https://claude.ai/code) with both the project and Biryani in it, and
  the chat saves the idea to GitHub. [Connect your account](https://claude.ai/connect-github)
  and check that you can pick the project's repo there. The rest of the loop, and the
  feedback form, work without this.
- **Something that is always on**, such as a home server, for [the timer](../how-to/set-up-the-timer.md).

## Steps

1. Install the [Claude GitHub App](https://github.com/apps/claude) on the repo.
2. Run `claude setup-token` and save the result as a repository secret named
   `CLAUDE_CODE_OAUTH_TOKEN`. Don't paste it anywhere else.
3. Copy everything in [templates/](../../templates) into the repo. Adjust `biryani.json` and
   the `checks` job in `pr.yml` to how your project is installed, tested and built. The
   first run adds the issue types and Biryani's part of CLAUDE.md.
4. Create an issue label named `feedback`, so the feedback form works.
5. Merge it all to `main`. Then add your first items by talking an idea through in a chat, or
   by hand as files in `docs/backlog/` ([the format](../../plugins/loop/skills/backlog/SKILL.md)). Start
   **Build next backlog item** from the Actions tab. If you already have a `docs/BACKLOG.md` table in
   Biryani's format, keep it and leave out both backlog files: the first run converts it.
6. Here in Biryani, add the project to [policy.json](../../policy.json), and copy its two workflow
   files to `compat/v1/<project>/`. Release checks both before it moves `v1`.
7. To have the timer start it, give it an `every` in `policy.json`, and give the timer's
   key access to it.

What goes in `biryani.json`: [project settings](../look-up/project-settings.md).
