#!/usr/bin/env bash
# After land.sh put a pull request on main: waits until GitHub shows it as merged, and
# removes its branch. MERGED is the commit.
set -e
repo="repos/$GITHUB_REPOSITORY"
echo "sha=$MERGED" >> "$GITHUB_OUTPUT"
if [[ -s "$RUNNER_TEMP/numbers.txt" ]]; then
  gh api "$repo/issues/$PR/comments" --silent -f body="In the backlog now:

$(cat "$RUNNER_TEMP/numbers.txt")" || true
fi
# GitHub notices by itself. Deleting the branch before that would show it as closed.
for _ in {1..12}; do
  if [[ "$(gh api "$repo/pulls/$PR" --jq .merged)" == true ]]; then
    gh api -X DELETE "$repo/git/refs/heads/$BRANCH" --silent || true
    exit 0
  fi
  sleep "${WAIT:-5}"
done
# An open pull request holds up the loop.
echo "::warning::#$PR is on main, but GitHub doesn't show it as merged, so it is closed and its branch stays."
gh api "$repo/issues/$PR/comments" -f body="This is on \`main\` as $MERGED." --silent || true
gh api -X PATCH "$repo/pulls/$PR" -f state=closed --silent || true
