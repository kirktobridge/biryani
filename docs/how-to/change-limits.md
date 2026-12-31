# Change the limits, or pause a project

[policy.json](../../policy.json) is read live by every project, so a change on `main` counts
from the next run on, without updating any project:

| Setting | What it does |
|---|---|
| `max_usage` | Skip a turn once this percentage of the 5-hour or weekly Claude limit is used |
| `back_to_back` | Start the next run right away while there is work |
| `paused` | Stop everything except runs you start by hand |
| `every` | Minutes between starts by [the timer](set-up-the-timer.md), 5 or more. Without it, the timer leaves the project alone |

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

To change one by hand, open [policy.json](../../policy.json) on GitHub, press the pencil, change
the number, and commit it straight to `main`. It counts within about five minutes, without a
release. A `max_usage` that isn't a number from 1 to 100 counts as 70.
