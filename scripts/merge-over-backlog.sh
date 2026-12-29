#!/usr/bin/env bash
# For merge.sh, when GitHub refuses a reviewed pull request because rows next to each
# other changed in docs/BACKLOG.md. Merges it into main item by item, and prints the
# commit. Fails, without having changed anything, if it conflicts anywhere else or if
# GitHub had another reason. Once main has the commits, GitHub marks the pull request as
# merged by itself.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/backlog-git.sh"
url="${PROJECT_URL:-https://github.com/$GITHUB_REPOSITORY.git}"
project="$RUNNER_TEMP/merge"
as=(-c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com'
  -c core.hooksPath=/dev/null -c credential.helper=
  -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f')
info=$(gh api "repos/$GITHUB_REPOSITORY/pulls/$PR")
title=$(jq -r .title <<< "$info")
# Closing it means no, also while the review was still running.
if ! jq -e --arg sha "$SHA" '.state == "open" and .draft != true and .head.sha == $sha' <<< "$info" > /dev/null; then
  echo 'It was closed, turned into a draft or changed since the review.' >&2; exit 1
fi

# Something else can land on main in between. Then try once more.
for _ in 1 2; do
  cd "$RUNNER_TEMP"
  rm -rf "$project"
  git "${as[@]}" clone --quiet --no-checkout --branch main "$url" "$project"
  cd "$project"
  # Exactly what was reviewed, whatever the branch says by now.
  git "${as[@]}" fetch --quiet origin "$SHA"
  if git merge-tree --write-tree origin/main "$SHA" > /dev/null; then
    echo "It doesn't conflict with main, so GitHub refused it for another reason." >&2; exit 1
  fi
  if ! tree=$(backlog_git merge-tree --write-tree origin/main "$SHA"); then
    echo 'It conflicts with main in more than neighboring backlog rows.' >&2; exit 1
  fi
  commit=$(git "${as[@]}" commit-tree "$tree" -p origin/main -p "$SHA" \
    -m "Merge pull request #$PR from ${GITHUB_REPOSITORY%%/*}/$BRANCH" -m "$title")
  if git "${as[@]}" push --quiet "$url" "$commit:refs/heads/main" >&2; then echo "$commit"; exit 0; fi
done
echo 'GitHub refused the push to main.' >&2
exit 1
