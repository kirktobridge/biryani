#!/usr/bin/env bash
# Puts the Q&A in the playtest issue, and closes the "Try it" issues it took over.
set -e
repo="repos/$GITHUB_REPOSITORY"
source "$BIRYANI/scripts/playtest-state.sh"
if [[ "$(gh api "$repo/issues/$ISSUE" --jq .state)" != open ]]; then
  echo "Issue #$ISSUE was closed in the meantime, so there is no playtest." | tee -a "$GITHUB_STEP_SUMMARY"; exit 0
fi
export OWNER="$GITHUB_REPOSITORY_OWNER"
"$BIRYANI/scripts/playtest-issue.sh" "$RUNNER_TEMP" > "$RUNNER_TEMP/issue.md"
mark=$(fingerprint < "$RUNNER_TEMP/issue.md")
printf '\n<!-- biryani:started %s %s -->\n' "$(date +%s)" "$mark" >> "$RUNNER_TEMP/issue.md"
gh api -X PATCH "$repo/issues/$ISSUE" -f title='Playtest time' -F body=@"$RUNNER_TEMP/issue.md" --silent
# Editing an issue notifies nobody. A comment does.
gh api "$repo/issues/$ISSUE/comments" -f body="@$OWNER, your playtest is ready. Nothing new gets built until you close this issue." --silent
gh label create triaged --repo "$GITHUB_REPOSITORY" --force --color 0e8a16 --description "Feedback is in the backlog"
while IFS=$'\t' read -r number _; do
  gh api "$repo/issues/$number/labels" -f 'labels[]=triaged' --silent
  gh api "$repo/issues/$number/comments" -f body="This is now part of the playtest in #$ISSUE, along with anything you wrote here." --silent
  gh api -X PATCH "$repo/issues/$number" -f state=closed --silent
done < "$RUNNER_TEMP/tryits.tsv"
echo "The playtest in #$ISSUE is ready." | tee -a "$GITHUB_STEP_SUMMARY"
