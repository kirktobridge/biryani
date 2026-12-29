#!/usr/bin/env bash
# Catches a backlog change under a name the loop doesn't pick up, which would otherwise
# wait forever without anyone being told. Fails if the pull request has only that in it.
# PR is its number. Says it once per pull request. Drafts are left alone.
set -euo pipefail
source "$BIRYANI/scripts/branch-names.sh"
repo="repos/$GITHUB_REPOSITORY"
info=$(gh api "$repo/pulls/$PR")
branch=$(jq -r .head.ref <<< "$info")
if [[ "$(jq -r .draft <<< "$info")" == true ]]; then echo 'A draft, so it is left alone.'; exit 0; fi
if [[ -n "$(kind_of "$branch")" ]]; then exit 0; fi
files=$(gh api --paginate "$repo/pulls/$PR/files?per_page=100" --jq '.[] | .filename, (.previous_filename // empty)')
rest=$(not_backlog <<< "$files")
if [[ -z "$(in_backlog <<< "$files")" && "$branch" != auto/* ]]; then exit 0; fi

if [[ "$branch" == auto/* ]]; then
  why="\`$branch\` starts with \`auto/\`, but isn't a kind of name the loop knows. It won't be merged for you."
elif [[ -z "$rest" ]]; then
  why="This only changes the backlog, but \`$branch\` isn't a name the loop picks up. It won't be reviewed or merged for you."
else
  why="This changes the backlog together with other files, on a branch the loop doesn't pick up. If you're building this yourself, that's fine: merge it when you're ready."
fi
mark='<!-- biryani:branch-name -->'
said=$(gh api --paginate "$repo/issues/$PR/comments?per_page=100" --jq ".[] | select(.user.login == \"github-actions[bot]\" and (.body | contains(\"$mark\"))) | .id")
if [[ -z "$said" ]]; then
  {
    echo "@$GITHUB_REPOSITORY_OWNER, $why"
    if [[ -z "$rest" || "$branch" == auto/* ]]; then
      printf '\n**To fix it**, either merge this yourself, or tell the chat that made it:\n\n> Close this pull request and save the change again with Biryani'"'"'s save-idea.sh, the way CLAUDE.md says.\n'
    fi
    printf '\n%s\n' "$mark"
  } > "${RUNNER_TEMP:-/tmp}/name.md"
  gh api "$repo/issues/$PR/comments" -F body=@"${RUNNER_TEMP:-/tmp}/name.md" --silent
  gh api "$repo/issues/$PR/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
fi
if [[ -z "$rest" || "$branch" == auto/* ]]; then echo "::error::$why"; exit 1; fi
echo "::notice::$why"
