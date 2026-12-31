# The brain

Where this is heading: Biryani decides which project gets to use Claude, when, and how
much, the way you want your usage shared. Today each project looks after itself.

## Today

- `policy.json` holds the limits for every project, and each run reads it live.
- One [timer](../../scripts/timer.py), run by the home server, starts each project as often as
  its `every` says, and runs then go back to back. There is no other timer.
- Projects don't know about each other. With two of them, both can start at 69% and go
  past the limit together, and whichever is quicker gets the most.

## Next: one place that starts everything

Biryani gets a **conductor**: a small script that runs often, looks at every project in
`policy.json`, and starts the one whose turn it is. No Claude needed to decide.

1. Read the Claude usage once, not once per project. *Built 2026-12-30, in the timer.*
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

*First step built 2026-12-28, and working on the real server since that evening.* The
server only keeps a few lines that fetch and run [timer.py](../../scripts/timer.py) from the
released version, and `every` in `policy.json` says how often each project starts. The
conductor can grow from that script: it already runs often, sees every project, and
arrives on the server by itself.

- **What wakes it:** GitHub's own timer runs hours late, so no project uses it anymore. The
  home server ticks every 5 minutes. If it's off, nothing gets restarted.
- **The key:** starting runs in other repos needs a key with Actions access to all of
  them. It stays in one place: on the server.

## Idea: watch it work, live

*Parked 2026-12-27.* A private screen that shows what Claude is doing right now in every
project, like looking over its shoulder at a terminal. Either of these would do:

- **A page on the home server**, open in a browser tab.
- **A Rainmeter skin** on the desktop, always in view: project, current step, last few
  lines, and how much of the Claude limit is used.

What we know so far:

- Biryani hides Claude's output today. The action's `show_full_output` setting would show
  it on GitHub's run page, but anyone can read that page in a public repo, and it can
  include keys and file contents.
- So the run would send its lines to the home server as it works. The server needs a safe
  way to receive them, such as a tunnel, and a key only the runs have.
- The page and the skin can both read from the server, so build that part first.
- It costs no Claude usage: a script passes on what Claude has already written.

Still to decide: everything Claude sees, or only what it says and the name of each step?

## Open questions

- What does a share count: runs, or how much of the Claude limit they used? Runs are
  simple, but one big item can use as much as ten small ones.
- Where does the conductor remember what each project has had?
