# The link that opens a chat about an issue: a UAT, or questions before building.
# Other scripts source this file.
# shellcheck shell=bash

# talk_link 190 'case 2 of ' -> the address. Without the second part it's about the whole issue.
# The issue's text stays out of it: Claude reads the issue, ticks included.
talk_link() {
  jq -rn --arg repo "$GITHUB_REPOSITORY" --arg issue "$1" --arg part "${2:-}" '
    "Talk my feedback on \($part)issue #\($issue) in \($repo) through with me, the way \"Feedback from an issue\" in CLAUDE.md says.\n\n" +
    "You may push to an auto/idea- branch and open the pull request, with Biryani\u0027s save-idea.sh. " +
    "You may comment on that issue, label it and close it, with Biryani\u0027s finish-talk.sh.\n\nWhat I noticed: " |
    "https://claude.ai/code?repositories=\($repo),kirktobridge/biryani&prompt=\(@uri)"'
}
