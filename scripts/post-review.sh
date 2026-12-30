#!/usr/bin/env bash
# Posts the review on the pull request. Fails when it asked for changes.
set -e
verdict=$(jq -r '.verdict // empty' <<< "${RESULT:-null}")
case "$verdict" in
  pass) title='Review: passed' ;;
  changes) title='Review: changes needed' ;;
  *) echo '::error::The review gave no verdict. Re-run this workflow.'; exit 1 ;;
esac
{
  printf '### %s\n\n' "$title"
  jq -r '.summary' <<< "$RESULT"
  if [[ -n "${PICTURES:-}" ]]; then printf '\n%s\n' "$PICTURES"; fi
  printf '\n[Screenshots and full run](%s)\n' "$RUN_URL"
  # decide.sh copies what follows the marker into the next playtest issue.
  if jq -e '.follow_ups | length > 0' <<< "$RESULT" > /dev/null; then
    printf '\n**For your next playtest:**\n<!-- follow-ups -->\n'
    jq -r --arg pr "$PR" '.follow_ups[] | "- \(gsub("\\s+"; " ")) (#\($pr))"' <<< "$RESULT"
  fi
} > comment.md
gh pr comment "$PR" --repo "$GITHUB_REPOSITORY" --body-file comment.md
[ "$verdict" = pass ]
