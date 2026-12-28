<!-- biryani:start (Biryani keeps this part up to date and replaces any change to it) -->
## New ideas

An unattended loop, [Biryani](https://github.com/kirktobridge/biryani), builds {{name}}
from `docs/BACKLOG.md`.

**When the user brings a new idea in a live chat, don't start building it.** Talk it
through first. Get the instructions with the command below, then read and follow
`/tmp/biryani/plugins/loop/skills/interview/SKILL.md`. If that fails, tell the user
instead of making up your own version.

`rm -rf /tmp/biryani && git clone -q --depth 1 --branch {{version}} https://github.com/kirktobridge/biryani /tmp/biryani`

This is not for fixes, for something the user wants built right now, or for runs that
nobody is watching, such as in GitHub Actions.
<!-- biryani:end -->
