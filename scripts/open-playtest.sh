#!/usr/bin/env bash
# Opens the "Playtest time" issue.
set -e
repo="repos/$GITHUB_REPOSITORY"
export OWNER="$GITHUB_REPOSITORY_OWNER"
"$BIRYANI/scripts/playtest-issue.sh" "$RUNNER_TEMP" > "$RUNNER_TEMP/issue.md"
gh label create playtest --repo "$GITHUB_REPOSITORY" --force --color 1d76db --description "Your feedback on the app"
number=$(gh api "$repo/issues" -f title='Playtest time' -F body=@"$RUNNER_TEMP/issue.md" \
  -f 'labels[]=playtest' -f "assignees[]=$OWNER" --jq .number)
# Locked issues still take comments from you, but not from strangers.
gh api -X PUT "$repo/issues/$number/lock" --silent
echo "The backlog is empty, so I opened playtest issue #$number." | tee -a "$GITHUB_STEP_SUMMARY"
