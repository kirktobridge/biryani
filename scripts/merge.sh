#!/usr/bin/env bash
# Merges a pull request that passed, or hands it to you.
set -e
repo="repos/$GITHUB_REPOSITORY"
source "$BIRYANI/scripts/branch-names.sh"
hand_over() {
  echo "::notice::$1"
  # Being assigned is what sends you the notification.
  gh api "$repo/issues/$PR/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
  exit 0
}
if [[ "$AUTO_MERGE" != true ]]; then hand_over 'Ready for you to merge.'; fi
# Claude must never change its own rules or automation unseen.
files=$(gh api --paginate "$repo/pulls/$PR/files?per_page=100" --jq '.[] | .filename, (.previous_filename // empty)')
if grep -qE '(^|/)(\.github|\.claude)/|(^|/)CLAUDE\.md$|^docs/AUTOMATION\.md$' <<< "$files"; then
  hand_over "This changes Claude's instructions or automation, so you decide."
fi
kind=$(kind_of "$BRANCH")
if [[ -z "$kind" ]]; then hand_over "The loop doesn't know this kind of branch name, so you decide."; fi
# An idea you talked through in a chat may only add to the backlog.
if is_chat_kind "$kind" && [[ -n "$(not_backlog <<< "$files")" ]]; then
  hand_over 'This idea changes more than the backlog, so you decide.'
fi
# The sha makes sure what merges is exactly what was reviewed.
if ! merged=$(gh api -X PUT "$repo/pulls/$PR/merge" -f merge_method=merge -f "sha=$SHA" --jq .sha); then
  # Neighboring rows in the backlog are no reason to stop.
  if ! merged=$("$BIRYANI/scripts/merge-over-backlog.sh"); then
    hand_over 'GitHub refused the merge. If it conflicts with main, the next build run fixes it.'
  fi
  # Deleting the branch before GitHub noticed would show it as closed instead of merged.
  for _ in {1..12}; do
    if [[ "$(gh api "$repo/pulls/$PR" --jq .merged)" == true ]]; then seen=yes; break; fi
    sleep "${WAIT:-5}"
  done
  if [[ "${seen:-}" != yes ]]; then
    echo "::warning::#$PR is on main, but GitHub doesn't show it as merged yet, so its branch stays."
    echo "sha=$merged" >> "$GITHUB_OUTPUT"; exit 0
  fi
fi
echo "sha=$merged" >> "$GITHUB_OUTPUT"
gh api -X DELETE "$repo/git/refs/heads/$BRANCH" --silent || true
