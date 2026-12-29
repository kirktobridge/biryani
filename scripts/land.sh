#!/usr/bin/env bash
# The only way a reviewed pull request gets onto main. Combines it with the newest main,
# the backlog item by item, and pushes that only if it is what the checks ran on.
# GitHub refuses the push if main moved in the meantime, and then it starts over, so
# nothing ever lands on a main it wasn't checked against. No Claude.
#
#   PR SHA BRANCH   what to land. SHA is exactly what was reviewed
#   TESTED          the commit the checks ran on: main and the pull request combined
#   TESTED_FROM     where to get that commit, if not from GitHub
#   SEEN            the main that its new items were compared with (blank = the one it started from)
#   SAME            what that found: see backlog.py
#   UNTESTED=ok     land it even if main moved: for projects without a list of checks
#
# Prints the commit, or puts the reason in $RUNNER_TEMP/why.txt, and exits with:
#   0  it's on main
#   1  it may not land, or something failed. Nothing has changed
#   2  it conflicts with main
#   4  an item was put on hold while it was being built
#   3  main has moved, so the checks have to run on the printed commit first. That is the
#      branch "combined" in $RUNNER_TEMP/merge
#   5  other items landed since its new ones were compared, so that comes first
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here/backlog-git.sh"
source "$here/branch-names.sh"
url="${PROJECT_URL:-https://github.com/$GITHUB_REPOSITORY.git}"
project="$RUNNER_TEMP/merge"
as=(-c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com'
  -c core.hooksPath=/dev/null -c core.quotePath=false -c credential.helper=
  -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f')
backlog_ok() { git show "$1:docs/BACKLOG.md" 2> /dev/null | "$here/check-backlog.py" - >&2; }

clash() { echo "$1" | tee "$RUNNER_TEMP/why.txt" >&2; exit "${2:-2}"; }

for _ in 1 2 3; do
  # Closing it means no, also while the review was still running.
  info=$(gh api "repos/$GITHUB_REPOSITORY/pulls/$PR")
  if ! jq -e --arg sha "$SHA" '.state == "open" and .draft != true and .head.sha == $sha' <<< "$info" > /dev/null; then
    echo 'It was closed, turned into a draft or changed since the review.' >&2; exit 1
  fi
  title=$(jq -r .title <<< "$info")
  cd "$RUNNER_TEMP"
  rm -rf "$project"
  git "${as[@]}" clone --quiet --no-checkout --branch main "$url" "$project"
  cd "$project"
  git "${as[@]}" fetch --quiet origin "$SHA"
  status=0
  tree=$(backlog_git merge-tree --write-tree origin/main "$SHA") || status=$?
  if [[ $status == 1 ]]; then clash "It conflicts with what landed on main in the meantime, in: $(tail -n +2 <<< "$tree" | sed -nE 's/^[0-7]{6} [0-9a-f]+ [1-3]\t//p' | sort -u | paste -sd ' ')"; fi
  if [[ $status != 0 ]]; then echo 'Git could not combine it with main.' >&2; exit 1; fi
  # One file per item: gives out numbers, checks how items hang together, writes the table.
  status=0
  tree=$(NUMBERS="$RUNNER_TEMP/numbers.txt" "$here/backlog.py" land "$tree" origin/main "$SHA" 2> "$RUNNER_TEMP/why.txt") || status=$?
  if [[ $status != 0 ]]; then cat "$RUNNER_TEMP/why.txt" >&2; fi
  if [[ $status == 2 || $status == 4 ]]; then exit "$status"; fi
  if [[ $status != 0 ]]; then exit 1; fi
  if git cat-file -e origin/main:docs/backlog/ORDER.md 2> /dev/null; then
    # A chat's hold counts from the moment its pull request is open.
    chats=$(gh api --paginate "repos/$GITHUB_REPOSITORY/pulls?state=open&per_page=100" --jq ".[] |
      select(.number != $PR and .draft != true and (.head.ref | startswith(\"auto/idea-\")) and .head.repo.full_name == .base.repo.full_name) | \"\(.number) \(.head.sha)\"")
    while read -r number other; do
      if [[ -z "$number" ]]; then continue; fi
      git "${as[@]}" fetch --quiet origin "$other"
      status=0
      "$here/backlog.py" held origin/main "$SHA" "$other" 2> "$RUNNER_TEMP/why.txt" || status=$?
      if [[ $status == 4 ]]; then echo "That is in #$number, which isn't merged yet." >> "$RUNNER_TEMP/why.txt"; fi
      if [[ $status != 0 ]]; then cat "$RUNNER_TEMP/why.txt" >&2; exit "$status"; fi
    done <<< "$chats"
    # Could one of its new items be the same idea as one that just landed?
    seen=$(git merge-base origin/main "$SHA")
    if [[ -n "${SEEN:-}" ]] && git merge-base --is-ancestor "$SEEN" origin/main 2> /dev/null; then seen=$SEEN; fi
    news=$("$here/backlog.py" news "$seen" origin/main "$SHA")
    if [[ -n "$news" ]]; then
      echo 'Other items landed since its new ones were compared.' >&2; exit 5
    fi
  fi
  # Each side can be fine by itself and the two together not.
  if ! backlog_ok "$tree" && backlog_ok "$SHA"; then clash 'Together with main, the backlog is broken.'; fi
  commit=$(git "${as[@]}" commit-tree "$tree" -p origin/main -p "$SHA" \
    -m "Merge pull request #$PR from ${GITHUB_REPOSITORY%%/*}/$BRANCH" -m "$title")

  # What differs from what the checks saw? Only the backlog may: the script above reads
  # that, and the project's checks have nothing to say about it.
  if [[ "${UNTESTED:-}" != ok ]]; then
    moved='(what the checks ran on is not known)'
    if [[ -n "${TESTED:-}" ]] && git "${as[@]}" fetch --quiet "${TESTED_FROM:-origin}" "$TESTED" &&
      [[ "$(git rev-parse --quiet --verify "$TESTED^2" || true)" == "$SHA" ]]; then
      moved=$(git "${as[@]}" diff --name-only --no-renames "$TESTED" "$commit" | not_backlog)
    fi
    if [[ -n "$moved" ]]; then
      echo "main has moved since the checks: $(head -5 <<< "$moved" | paste -sd ' ')" >&2
      git update-ref refs/heads/combined "$commit"
      echo "$commit"; exit 3
    fi
  fi
  if git "${as[@]}" push --quiet "$url" "$commit:refs/heads/main" >&2; then echo "$commit"; exit 0; fi
done
echo 'GitHub refused the push to main.' >&2
exit 1
