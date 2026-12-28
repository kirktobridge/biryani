#!/usr/bin/env bash
# You ticked Start: says so right away, even if the Q&A has to wait for other work.
set -e
repo="repos/$GITHUB_REPOSITORY"
source "$BIRYANI/scripts/playtest-state.sh"
body=$(gh api "$repo/issues/$ISSUE" --jq .body)
if ! is_pressed "$body"; then echo 'Start is not ticked any more.'; exit 0; fi
cat > "$RUNNER_TEMP/starting.md" <<'END'
**Getting your playtest ready.** Claude finishes what it's in the middle of, then puts the Q&A here and tells you in a comment. That usually takes a few minutes. If you're over the usage limit, it waits until there is room.

Changed your mind? Close this issue.

<!-- biryani:starting -->
END
gh api -X PATCH "$repo/issues/$ISSUE" -F body=@"$RUNNER_TEMP/starting.md" --silent
