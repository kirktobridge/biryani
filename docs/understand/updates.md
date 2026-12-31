# How updates reach projects

Projects point at `@v1`. The workflows, scripts and [Claude's instructions](../look-up/prompts.md) all come from
there, and only `policy.json` is read live. The [Release button](../how-to/release.md) moves `v1`.

Each project updates itself at the start of its next run, with a plain script:

| What | How |
|---|---|
| Workflows, scripts and Claude's instructions | Always come from `v1` |
| The issue types, and Biryani's part of CLAUDE.md | Written to the project's `main` in one commit, if they differ and `auto_update` is on |
| The scripts that check the screens | The same, if the project has `screens` in `.github/biryani.json` |
| The project's workflow files | Never changed for you: the loop isn't allowed to |
| Backlog, settings, tests, the rest of CLAUDE.md | Never touched |

Those updates have no pull request of their own: pressing Release was your OK. If
something is left for you, such as `auto_update` being off, a workflow file that lacks
something new, or a `v2`, you get **one** issue. It closes by itself once it's sorted
out. If you close it, you won't hear about the same thing again.

**The promise:** moving `v1` never needs a change to a project's workflow files. Anything
that does becomes `v2`, and projects on `v1` keep running as they are.
