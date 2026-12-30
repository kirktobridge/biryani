#!/usr/bin/env bash
# Keeps one issue about Claude usage that can't be read: no-reading.sh yes|no
# (could it be read?). The first miss only leaves the issue, since it may be a hiccup.
# The second in a row notifies the owner, once. A reading closes it.
# It has its own label: "run-failed" would stop runs before they look at usage again.
set -e
repo="repos/$GITHUB_REPOSITORY"
found=$(gh api "$repo/issues?labels=no-usage-reading&state=open" --jq '.[0] | select(. != null) | "\(.number) \(.assignees | length)"')
read -r issue told <<< "$found" || true
if [[ "$1" == yes ]]; then
  if [[ -n "$issue" ]]; then gh api -X PATCH "$repo/issues/$issue" -f state=closed --silent; fi
elif [[ -z "$issue" ]]; then
  gh label create no-usage-reading --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude usage could not be read"
  gh api "$repo/issues" -f title='Claude usage could not be read' -f 'labels[]=no-usage-reading' --silent \
    -f body="An automatic run could not read how much of your Claude plan is used, so it skipped its turn. The timer tries again, and this issue closes itself once a reading works."
elif [[ "$told" == 0 ]]; then
  gh api "$repo/issues/$issue/comments" --silent \
    -f body="@$GITHUB_REPOSITORY_OWNER, it failed again, so nothing gets built until a reading works. The timer keeps trying.

If Claude itself is down, just wait. Otherwise the key has probably expired: run \`claude setup-token\` and save the result as this repository's \`CLAUDE_CODE_OAUTH_TOKEN\` secret. Runs you start by hand go ahead without a reading."
  gh api "$repo/issues/$issue/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
fi
