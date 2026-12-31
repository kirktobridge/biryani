# Project settings

What goes in `.github/biryani.json`:

| Setting | What it is |
|---|---|
| `name` | What to call the project. Blank means the repo's name |
| `auto_update` | `true` keeps the issue types and Biryani's part of CLAUDE.md up to date. Otherwise you only get an issue when they're behind |
| `node` | Node version to install. Leave it out for other languages |
| `setup` | Commands that install what the project needs |
| `commands` | Commands Claude may run by itself. Include your tests and, if you can, one that drives the app in a headless browser: the more it can check, the less is left for you |
| `checks` | The commands that the `checks` job in `pr.yml` runs, after `setup`. If `main` changes before a pull request is merged, Biryani runs them again on both together. Keep the two the same |
| `screens` | The file that lists the views to check in a browser. Biryani then keeps [the script that checks them](../understand/checking-screens.md) in your project. Leave it out if you don't use that |
| `always_block` | Changes the reviewer must never let through |
| `review_criteria` | How the app has to look, one sentence each. A change that breaks one goes back, so only list what you can point at, such as "Buttons are a normal size for what they do" |
| `review_notes` | The same, for matters of taste, such as "Labels are short and plain". What breaks one is only noted under the review |
| `site` | Address of the live app, for UAT and playtest issues |
| `live_workflow` | Workflow file that publishes the app, started after each merge |
| `feedback_note` | Reminder shown wherever you're asked for feedback |
