#!/usr/bin/env bash
# Hands a stuck pull request to the owner: needs-you.sh NUMBER "why, in one sentence".
# The comment is what notifies him. Assigning someone who already is does nothing.
set -e
repo="repos/$GITHUB_REPOSITORY"
gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
gh api "$repo/issues/$1/labels" -f 'labels[]=needs-you' --silent
gh api "$repo/issues/$1/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
gh api "$repo/issues/$1/comments" --silent -f body="@$GITHUB_REPOSITORY_OWNER, this needs you, and nothing else gets built until then. $2

To have Claude try again, remove the \`needs-you\` label. To drop it, close this pull request."
