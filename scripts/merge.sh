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
# An idea you talked through in a chat may only add to the backlog. The loop's own fixes may
# change more, such as a test that broke on main: those passed the checks and a review, like
# any other change it makes.
if is_chat_kind "$kind" && [[ -n "$(not_backlog <<< "$files")" ]]; then
  by_others=$(gh api --paginate "$repo/pulls/$PR/commits?per_page=100" --jq '.[] | select(.author.login != "github-actions[bot]") | .sha')
  for commit in $by_others; do
    changed=$(gh api --paginate "$repo/commits/$commit?per_page=100" --jq '.files[] | .filename, (.previous_filename // empty)')
    if [[ -n "$(not_backlog <<< "$changed")" ]]; then hand_over 'The chat changed more than the backlog, so you decide.'; fi
  done
fi
# land.sh puts it on main only if the checks ran on exactly this combination with main.
land() { MERGED=$("$BIRYANI/scripts/land.sh"); }
status=0
# The merge commit that GitHub made when this run started, which is what the checks ran on.
export TESTED="${GITHUB_SHA:-}"
land || status=$?
if [[ $status == 3 ]] && ! jq -e '(.checks // []) | length > 0' "$RUNNER_TEMP/settings.json" > /dev/null; then
  echo '::warning::main has moved since the checks. They only run again if .github/biryani.json has a list of "checks", so this lands without.'
  status=0
  UNTESTED=ok land || status=$?
fi
case $status in
  0) export MERGED; "$BIRYANI/scripts/landed.sh" ;;
  2) "$BIRYANI/scripts/send-back.sh" "It passed, but it can't be merged like this. $(cat "$RUNNER_TEMP/why.txt")" ;;
  4) "$BIRYANI/scripts/on-hold.sh" ;;
  5) # The next run does it: see compare-ideas.sh.
    gh api "$repo/issues/$PR/comments" --silent -f body="Passed. Other items have landed in the backlog since the review, so the next run first compares them with the new ones here. If two mean the same, you get a question.

<!-- biryani:recheck $SHA -->"
    echo '::notice::Other items landed since the review, so the next run compares them first.' ;;
  3) # The next run does it: see decide.sh and recheck.sh.
    gh api "$repo/issues/$PR/comments" --silent -f body="Passed. \`main\` has changed since the checks ran, so the next run checks both together before this is merged. That takes no Claude.

<!-- biryani:recheck $SHA -->"
    echo '::notice::main has moved, so the checks run again on both together.' ;;
  *) hand_over 'This could not be merged. The log of this step says why.' ;;
esac
