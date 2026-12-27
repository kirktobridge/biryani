#!/usr/bin/env bash
# The first failure leaves an open issue and the next turn tries again. A second one
# in a row stops automatic runs and notifies you.
set -e
repo="repos/$GITHUB_REPOSITORY"
status=unknown
source <("$BIRYANI/scripts/claude-usage.sh")
if [[ "$status" == rejected ]]; then
  echo 'This run used up your Claude limit. That does not count as a failure; it tries again once there is room.' | tee -a "$GITHUB_STEP_SUMMARY"
  exit 0
fi
issue=$(gh api "$repo/issues?labels=run-failed&state=open" --jq '.[0].number // empty')
if [[ -z "$issue" ]]; then
  gh label create run-failed --repo "$GITHUB_REPOSITORY" --force --color b60205 --description "An automated run failed"
  gh api "$repo/issues" -f title='A build run failed' -f 'labels[]=run-failed' --silent \
    -f body="[This run]($RUN_URL) failed. The next one tries again, and closes this issue if it works."
else
  gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
  gh api "$repo/issues/$issue/comments" --silent \
    -f body="@$GITHUB_REPOSITORY_OWNER, [it failed again]($RUN_URL), so timed runs have stopped. Close this issue to start them again."
  gh api "$repo/issues/$issue/labels" -f 'labels[]=needs-you' --silent
  gh api "$repo/issues/$issue/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
fi
