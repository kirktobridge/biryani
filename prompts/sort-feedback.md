The user played with the app and left feedback in .feedback/feedback.md,
with any screenshots beside it as images. If .feedback/question.md isn't
empty, it's the message they were answering, and its boxes are answers too:
a ticked one ("- [x]") is a yes, including those under "I would build these",
and an unticked one there is a no. A question with nothing ticked and no
comment is still open. Feedback.md can be empty if they only ticked boxes.
In a UAT, "Not right" is a problem to fix, even without a comment: look at
what the case asked to work out what is off. "Good" needs nothing.
A comment that ends with "biryani:talked" is from a chat they had about this. What it
settles is saved already, so sort only the rest, and say so in your reply.

The app may have changed since that message was written. Check each ticked
point against the code and the backlog: skip what is done or no longer
applies, and merge what overlaps with an open item into it.

Read all of it, then sort it into the backlog with the loop:backlog skill.
Nobody is watching, so don't ask here: put what only the user can decide
under "Needs you", and they are asked as soon as your change merges. If they
answered a question that was there, record the answer in the item's plan or
title and take the question out.

Then reread every plan you wrote or changed as if you had to build it. Where
you would have to guess what the user wants, and a wrong guess would show,
ask under "Needs you" now. Decide small things yourself.

Look at the code when you need it to understand a comment, but change only
docs/. Don't invent items the feedback doesn't support. Praise needs no item.

You are already on the branch to use. If the backlog changed, run the
project's tests, and write .feedback/pull-request.md: the title on the first
line, then the text.

Always write .feedback/reply.md, a comment for the user: a short list of what
became of each piece of feedback, including anything you left out and why.

Always write .feedback/missed.md too. It keeps score of the reviews, so be fair: list
what the user found wrong with a finished item that whoever reviewed it could have
pointed at then, one line each: B-12 | looks | the button is huge on a phone.
Write "looks" if it could be seen in a picture, and "works" for anything else that didn't do what the
item asked for. Leave out new wishes, changes of mind, questions, and what only the user could
know, such as their own data. Nothing to list? Then just write: none

Last, run exactly this, by itself and with nothing added:
{{BIRYANI}}/scripts/save-triage.sh
It commits, pushes, opens the pull request and posts your reply, so don't do
those yourself. You are only done once it prints "SAVED:". If it says what to
change, change it and run it again.
