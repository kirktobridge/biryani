#!/usr/bin/env bash
# How often this pull request was sent back for its looks, and the last review that asked for changes on this pull request, for the next reviewer. That
# one starts fresh and can't read comments. Only what Biryani posted itself counts.
set -euo pipefail
reviews=$(gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$PR/comments?per_page=100" --jq '.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("### Review: "))) | {body}' | jq -s .)
echo "rounds=$(jq '[.[] | select(.body | contains("<!-- biryani:looks -->"))] | length' <<< "$reviews")" >> "$GITHUB_OUTPUT"
last=$(jq -r 'last | .body // "" | select(startswith("### Review: changes needed")) | split("\n[Screenshots and full run]")[0]' <<< "$reviews")
if [[ -z "$last" ]]; then exit 0; fi
end="end-$RANDOM$RANDOM$RANDOM"
{
  echo "last<<$end"
  echo 'This was sent back before. First check that each blocking problem in the review below is really'
  echo 'gone, on the pictures if it was about looks. Then review the rest as usual. If the code or a'
  echo '"Looks:" line shows that the earlier review was wrong, accept that.'
  printf '\nThe earlier review:\n\n%s\n\nThat was the earlier review.\n' "$last"
  echo "$end"
} >> "$GITHUB_OUTPUT"
echo 'This was sent back before, so the reviewer gets to see why.'
