<!-- biryani:start (Biryani keeps this part up to date and replaces any change to it) -->
## New ideas

An unattended loop, [Biryani](https://github.com/kirktobridge/biryani), builds {{name}}
from `docs/BACKLOG.md`.

**When the user brings a new idea in a live chat, don't start building it.** Talk it
through first. Get the instructions with the command below, then read and follow
`/tmp/biryani/plugins/loop/skills/interview/SKILL.md`. If that fails, tell the user
instead of making up your own version.

`rm -rf /tmp/biryani && git clone -q --depth 1 --branch {{version}} https://github.com/kirktobridge/biryani /tmp/biryani`

**Save every backlog change with Biryani's script.** That means anything a chat changes in
`docs/BACKLOG.md`, `docs/backlog/` or `docs/plans/` by itself: a new idea, an answer to a question under
"Needs you", a new order. Get Biryani with the command above, then run this inside the
project:

`/tmp/biryani/scripts/save-idea.sh TOPIC COMMIT_MESSAGE_FILE PULL_REQUEST_TEXT_FILE`

It names the branch `auto/idea-TOPIC`, pushes it and opens the pull request. The user allows
that branch and that pull request, even if this session was given another branch. Don't pick
a name or open the pull request yourself: the loop doesn't see other names, and the change
would wait forever. It's only saved once the script prints `SAVED:` and a link. Give the
user that link. If it prints anything else, say plainly that it isn't saved.

Before you ask the user a question from "Needs you", look in the closed issues labeled
`playtest`: they may have answered it there. Then save that answer instead of asking again.

**Feedback from an issue.** When the user wants to talk through a UAT or a "Questions before I
build" issue, get Biryani with the command above and follow the same `SKILL.md`, starting at its
part "Feedback from an issue". That goes for fixes too. It ends with
`/tmp/biryani/scripts/finish-talk.sh`, which comments on the issue and closes it. The user allows that.

The script `save-idea.sh` is not for backlog changes that belong to code you're building with the user.

Otherwise, the interview is not for fixes, for something the user wants built right now, or for runs that
nobody is watching, such as in GitHub Actions.
<!-- biryani:end -->
