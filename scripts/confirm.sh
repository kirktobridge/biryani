#!/usr/bin/env bash
# Checks that Claude really did what this run was for, and fails the run if not.
set -e
repo="repos/$GITHUB_REPOSITORY"
case "$MODE" in
  new|resume)
    url=$(gh pr list --repo "$GITHUB_REPOSITORY" --head "$BRANCH" --state all --json url --jq '.[0].url // empty')
    if [[ -n "$url" ]]; then
      echo "Opened $url" >> "$GITHUB_STEP_SUMMARY"
    elif git diff --quiet "$START" HEAD; then
      echo '::error::Claude made no progress in this run.'; exit 1
    else
      echo "::notice::Not finished yet. The work is saved on $BRANCH and the next run carries on."
    fi ;;
  fix)
    if [[ "$(gh api "$repo/pulls/$PR" --jq .head.sha)" == "$OLD_SHA" ]]; then
      if [[ "$FIX_RESULT" != success ]]; then echo '::error::Claude was cut off before it changed anything.'; exit 1; fi
      gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
      gh api "$repo/issues/$PR/labels" -f 'labels[]=needs-you' --silent
      gh api "$repo/issues/$PR/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
      echo "::warning::Claude changed nothing on #$PR, so it's yours now."
    fi ;;
  triage)
    replies=$(gh api --paginate "$repo/issues/$ISSUE/comments?per_page=100" --jq '.[] | select(.user.login == "claude[bot]") | .id' | wc -l)
    url=$(gh pr list --repo "$GITHUB_REPOSITORY" --head "$BRANCH" --state all --json url --jq '.[0].url // empty')
    if (( replies == 0 )) && [[ -n "$url" ]]; then
      gh api "$repo/issues/$ISSUE/comments" -f body="Your feedback is sorted into the backlog in $url." --silent
    elif (( replies == 0 )); then
      echo "::error::Claude didn't report back on #$ISSUE, so its feedback will be sorted again next run."; exit 1
    fi
    gh label create triaged --repo "$GITHUB_REPOSITORY" --force --color 0e8a16 --description "Feedback is in the backlog"
    gh api "$repo/issues/$ISSUE/labels" -f 'labels[]=triaged' --silent
    gh api -X PATCH "$repo/issues/$ISSUE" -f state=closed --silent # a feedback form is still open
    if [[ -z "$url" ]]; then echo carry_on=yes >> "$GITHUB_OUTPUT"; fi ;;
esac
