# Give ideas and feedback

- **Talk an idea through** when it's big or vague: New issue → **Talk through an idea**
  opens a chat with Claude, filled in and ready. It asks a few short rounds of
  questions, plays back what it understood, and after your OK the idea goes into the
  backlog and gets built. If you can say it in two sentences, use the form instead.
  It's saved once the chat gives you a link to a pull request. No link, not saved.
- **OK ideas before they're built.** Anything you didn't ask for yourself waits in
  the backlog's "Needs you" column with an example and the risk. Your answer in a
  playtest issue, or in a chat with Claude, releases it.
- **UAT issues** appear when an item marked `ask` in the backlog's Feedback column
  ships. Each has one to five short cases about that one feature: do this, then judge
  that. Tick **Good** or **Not right**, comment if you like, and close it.
- **Talk feedback through** when a tick or a comment isn't enough. In a UAT there is a link under
  each case and one for the whole issue, and "Questions before I build" has the same. It opens a
  chat that knows which one you mean and reads your ticks. Once you agree, it saves the change,
  leaves a note and closes the issue. Want to judge the other cases later? Then it stays open,
  and when you close it only the rest is sorted.
- **"Ready to playtest"** appears when nothing is left to build. It has a **Start**
  box and no list, so it can wait as long as you like without costing anything or
  going out of date. Close it without starting to skip the round.
- **Start** has Claude check the reviewer's notes against the app as it is right then,
  and put a short Q&A in the same issue. Tick your answers, comment with what you
  noticed, then **close the issue**. Whatever is still ticked gets built, so untick
  everything if you want none of it.
- **"Questions before I build" issues** appear when your feedback or a plan leaves
  something only you can decide. Tick or comment, then close it. Only the items it
  names wait for you.
- **Feedback at any other time:** Issues → New issue → **Idea or feedback**. It's
  sorted as soon as you submit it, and the issue closes by itself.
- **Pull requests assigned to you** need a decision. Claude stops on a pull
  request after four rounds, if it can't make progress, or if its checks never
  started. It labels it `needs-you` and says why in a comment. Remove the label to
  give it four new rounds.

## UAT or playtest?

| | UAT | Playtest |
|---|---|---|
| Question | Did we build this right? | Is this the right app, and what's next? |
| Covers | One feature that just shipped | The whole app |
| Format | A few cases: do this, judge that | Free roaming, and a short Q&A |
| Leads to | Fixes | New ideas and priorities |

**You judge, machines check.** Whatever a test or a headless browser can settle has to be
an automatic check, never a UAT case. What's left is what needs a person: does it make
sense, does it feel right, does it match your real life. A script
([check-uat.sh](../../scripts/check-uat.sh)) sends work back when a UAT is missing or half
written, before the reviewer spends any time on it, and the reviewer sends back cases
that a machine could do.

## Which one first?

Any order works. While a playtest is under way, the app holds still, and nothing you
write gets lost.

| What you do | What happens |
|---|---|
| Close a UAT with everything Good and no comment | Nothing. It's done |
| Close a UAT with a "Not right" or a comment | It's sorted into the backlog and built |
| Talk a UAT through in a chat | The chat saves it and closes the UAT. The loop doesn't sort it again |
| Talk about one case, and close the UAT yourself later | Only the other cases and new comments are sorted |
| Close a UAT with a "Not right", then tick Start | It's sorted first, then the Q&A takes it into account |
| Tick Start with UATs still open | The playtest links to them. They stay open and optional |
| Close a UAT during a playtest | It's sorted after you close the playtest |
| Tick Start while something is being built | That finishes first, and nothing new starts |
| Tick Start over the usage limit | The Q&A waits until there is room |
| Send the feedback form during a playtest | It's sorted after you close the playtest |
| Tick Start, then walk away | After 24 hours building goes on. The Start box comes back, unless you had ticked or written something |
