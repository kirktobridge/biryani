#!/usr/bin/env bash
# How often this pull request was sent back for its looks, and the last review that asked for changes on this pull request, for the next reviewer. That
# one starts fresh and can't read comments. Only what Biryani posted itself counts.
set -euo pipefail
reviews=$(gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$PR/comments?per_page=100" --jq '.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("### Review: "))) | {body}' | jq -s .)
echo "rounds=$(jq '[.[] | select(.body | contains("<!-- biryani:looks -->"))] | length' <<< "$reviews")" >> "$GITHUB_OUTPUT"
last=$(jq -r 'last | .body // "" | select(startswith("### Review: changes needed")) | split("\n[Screenshots and full run]")[0]' <<< "$reviews")
if [[ -z "$last" ]]; then exit 0; fi
text=$(REVIEW="$last" "$BIRYANI/scripts/prompt.py" sent-back-before)
end="end-$RANDOM$RANDOM$RANDOM"
printf 'last<<%s\n%s\n%s\n' "$end" "$text" "$end" >> "$GITHUB_OUTPUT"
echo 'This was sent back before, so the reviewer gets to see why.'
