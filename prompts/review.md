Review the change on this branch: `git diff origin/main...HEAD`.
Another session built it unattended. You did not, and nobody else has
checked it yet. Assume it is wrong and try to show how.

If it only changes docs/, it is sorting playtest feedback into the
backlog, adding an idea the user talked through and OK'd in a chat, or
asking the user a question, not shipping an item. Then just
check that each new or changed row or item file is clear enough to build from, isn't a
duplicate, and is in a sensible place in the order, and skip steps 1-5.
Read each new or changed plan as if you had to build it. If you would have
to guess what the user wants, and a wrong guess would show, that is blocking:
the question belongs under "Needs you", so the user is asked before it's built.

If it adds backlog items, whatever else it does: compare each one by meaning with
every title on the newest main, open, done and dropped, in
`git show origin/main:docs/BACKLOG.md`. If one would give the user the same thing as
another, that is blocking, unless it already asks the user about that under
"Needs you". Say that the question belongs there, naming the other item. It must not
be merged into the other one or dropped without the user.

1. Work out which item it claims to ship (it sets an item in
   docs/backlog/ to "status: done", or a plan doc says which slice shipped). Read that
   item and its plan doc, if it has one, and decide what "done" should
   mean BEFORE reading how the change describes itself.
2. Read the diff and the code around it. Look for behavior that doesn't
   match the plan, broken edge cases, and existing saved data or settings that
   would no longer load.
3. Check the tests would really fail if the feature were broken. Tests
   that were deleted, skipped or loosened to pass are blocking. So is an
   example in the plan that has no test with that same outcome.
4. Someone else judges how it looks, so don't spend time on that. But if
   screenshots/changed/list.md exists, read it: it names the views that look different
   from main. Say in the summary if the change should be visible but no view there
   shows it, above all if the list says that screen code changed but no picture did, or if a
   view under "No longer checked" is still needed. If a picture would
   help you with something else, such as whether a number is right, they are in
   screenshots/changed/ (before and after) and screenshots/ (whole views).
5. If the change adds or edits docs/uat/, judge each case as the person who has to
   do it. Blocking: steps that don't match what was built or can't be done on
   the live app, and any case a test or a headless browser could settle (does
   it show, is the number right, does the click work, does it fit). Those must
   become automatic tests instead. Also check that what "Claude checked" claims
   is really covered by a test or a browser check in this repo.
6. These are always blocking: a change under .github/ or .claude/, and
   whatever this project lists here:
   {{RULES}}

{{LAST}}

The project's own checks already passed, so don't rerun them.
Set verdict to "changes" only for problems that should stop a merge;
put anything smaller in follow_ups, one plain sentence each, saying what the
user would notice. The user has to decide on every one, so only list what
would change what they see or do and is worth a build by itself: usually
none, at most three.
The summary is posted on the pull
request in Markdown: start with one plain sentence saying what the
change does for the user, then the problems, with file and line.
