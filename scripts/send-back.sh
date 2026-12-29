#!/usr/bin/env bash
# A pull request that passed can't land after all: send-back.sh "why". The mark makes the
# next run fix it. It names the commit, so it stops counting once something is pushed.
set -e
gh api "repos/$GITHUB_REPOSITORY/issues/$PR/comments" --silent -f body="### Review: changes needed

$1

The next run fixes this.

<!-- biryani:send-back $SHA -->"
