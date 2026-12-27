# The brain

Where this is heading: Biryani decides which project gets to use Claude, when, and how
much, the way you want your usage shared. Today each project looks after itself.

## Today

- `policy.json` holds the limits for every project, and each run reads it live.
- Each project starts itself: a home server sends "start a run" every two hours, with
  GitHub's own timer as a backup, and runs then go back to back.
- Projects don't know about each other. With two of them, both can start at 69% and go
  past the limit together, and whichever is quicker gets the most.

## Next: one place that starts everything

Biryani gets a **conductor**: a small script that runs often, looks at every project in
`policy.json`, and starts the one whose turn it is. No Claude needed to decide.

1. Read the Claude usage once, not once per project.
2. Ask each project whether there is work, without starting a build.
3. Pick a project by the rules below, and start its run.

`policy.json` would grow with it, for example:

```json
{
  "max_usage": 70,
  "projects": {
    "kirktobridge/scheddy": { "priority": "normal", "share": 3 },
    "kirktobridge/another": { "priority": "normal", "share": 1 },
    "kirktobridge/urgent": { "priority": "high" }
  }
}
```

### Whose turn is it?

Decided 2026-12-27: priorities and shares, both.

1. **Leave out** projects that are paused, have nothing to build, or are waiting for
   your feedback. What they would have used goes to the others, so nothing sits idle.
   They don't save it up for later.
2. **Priority first.** A project with `high` goes before `normal`, and `normal` before
   `low`. A lower one gets its turn when nothing above it has work.
3. **Then shares.** Between projects with the same priority, a share of 3 gets about
   three times as much as a share of 1. Leaving it out means 1.

Without either setting, projects simply take turns.

No hours are kept free for your own use of Claude. `max_usage` is enough for now.

Projects would stop starting their own next run and tell the conductor they're done.
In the code that is one place: `scripts/start-next.sh`. The limits already come from
one place too: `scripts/policy.sh`.

## Replacing the home server's script

Today's script starts one project with a key that only works for that project. The
conductor takes over that job, so the server would only have to wake Biryani, or
nothing at all.

- **What wakes it:** GitHub's timer runs hours late, so something reliable still has to
  tick. A single "wake Biryani" call from the home server covers every project. The
  conductor could also run on the server itself.
- **The key:** starting runs in other repos needs a key with Actions access to all of
  them. That is more power than today's key has, so it belongs in one place only.

## Open questions

- What does a share count: runs, or how much of the Claude limit they used? Runs are
  simple, but one big item can use as much as ten small ones.
- Where does the conductor remember what each project has had?
