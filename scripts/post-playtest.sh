#!/usr/bin/env bash
# Puts the Q&A in the playtest issue.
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
echo "The playtest in #$ISSUE is ready." | tee -a "$GITHUB_STEP_SUMMARY"
