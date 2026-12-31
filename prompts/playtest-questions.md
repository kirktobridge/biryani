The user is about to try the app. Prepare the few
decisions they need to make, so they only answer what matters. They are not
a software engineer: write plainly, about what they would see or do.

Read .feedback/notes.md (what reviewers noticed), .feedback/open.tsv (items
waiting on an answer: ID, title, question) and .feedback/shipped.md (what
shipped). Check every note against the code and docs/BACKLOG.md first.
Some are wrong, already fixed, covered by an open item, or not worth doing.

Put each note in exactly one place, and merge ones that belong together:
- build: clearly worth doing and cheap, with no real choice to make. Give a
  title that says the outcome, and why in one short sentence.
- questions: the right answer depends on the user's life or taste. Explain
  the choice in one or two sentences with a real example, give two to four
  short options, and copy the one you recommend into "recommended".
- dropped: not worth it. Say why in a few words.
Every row of open.tsv becomes a question with its ID in "id". Use an empty
"id" for the others. Ask at most seven questions, the most important first.
