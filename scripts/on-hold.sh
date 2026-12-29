#!/usr/bin/env bash
# A finished pull request whose item was put on hold in the meantime: only the owner knows
# which of the two counts. Once he removes the label, recheck.sh looks again.
set -e
"$BIRYANI/scripts/needs-you.sh" "$PR" "It's finished, but $(cat "$RUNNER_TEMP/why.txt")

To merge it after all, take the item off hold in a chat first (or close the pull request that holds it), and then remove the label.

<!-- biryani:recheck $SHA -->"
echo "::notice::On hold, so #$PR waits for you."
