# Roadmap

As of 2026-12-27. Update this when something is proven, decided or finished.

## The goal

Claude works through project backlogs by itself on the owner's subscription, without
slamming his usage. He does ideas, feedback and product vision. Biryani is the part
every project shares. [Scheddy](https://github.com/kirktobridge/scheddy) is the first.

## Seen working for real

Picking and building items, reviews that ask for changes, fixing them, merging, runs
starting the next run, saving and resuming unfinished work, retrying after a failure,
updating the live site, sorting feedback into the backlog, questions before building,
and a UAT from start to finish.

## Built, not seen for real

- Ticking **Start** on a playtest, its Q&A, and building pausing until it's closed
- Waiting at 70% usage
- Stopping to ask for help after repeated failures
- The feedback form
- **Talk through an idea**: the interview, and its backlog change merging by itself

## Next, in order

1. **First real playtest**: Start on
   [Scheddy #44](https://github.com/kirktobridge/scheddy/issues/44), once its backlog
   is empty. Check that everything worked, and fix what didn't.
2. **`v1`**: projects point at `v1` instead of an exact commit. Proposed with it: a
   Release button that runs the tests and then moves the label.
3. **Setup steps and a second project.** The real test of "reusable". Project not
   picked yet.
4. **Improve the interview from real use.** It's the idea-to-backlog pipeline. If it holds
   up, Biryani probably replaces the owner's older Consultant project.
5. **[The brain](BRAIN.md)**: share usage between projects. Only matters with two.

Parked: a [private live view](BRAIN.md), and a daily check-in that books feedback time.

## Decided, and why

- **70% cutoff, no reserved hours.** Leaves room for the owner's own use of Claude.
- **Runs go back to back.** The home server's 2-hour timer only restarts things after a
  pause, a failure or an idle spell.
- **Feedback is optional per item.** Only items marked `ask` get a UAT.
- **UAT and playtest are separate.** UAT asks if one feature was built right. A playtest
  is for ideas about the whole app.
- **UAT cases are only what a machine can't judge.** The rest must be automatic checks.
- **A playtest waits for Start.** Refreshing it after every change wasted usage, and the
  app must hold still while he tests.
- **Interviews happen in a live chat, not on GitHub.** They need fast back and forth;
  building doesn't. Clear, small things use the form. The style borrows from Consultant's
  triage, Matt Pocock's "grilling" skill and example mapping, but stops as soon as a
  builder wouldn't have to guess.
- **Ideas he didn't ask for wait for his OK.** So the loop can't invent its own work.
- **Projects point at an exact version.** A half-finished change can't break them.
