#!/usr/bin/env bash
# Closes the issue an earlier failure left, now that a run worked.
set -e
repo="repos/$GITHUB_REPOSITORY"
for issue in $(gh api "$repo/issues?labels=run-failed&state=open" --jq '.[].number'); do
  gh api -X PATCH "$repo/issues/$issue" -f state=closed --silent
done
