#!/usr/bin/env bash
# Reads the project's .github/biryani.json from main, never from the branch under
# review, and passes it on to the workflow. Also adds what policy.json says.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
file="$RUNNER_TEMP/settings.json"
if ! gh api "repos/$GITHUB_REPOSITORY/contents/.github/biryani.json?ref=main" -H 'Accept: application/vnd.github.raw+json' > "$file" ||
  ! jq -e 'type == "object"' "$file" > /dev/null; then
  echo '::error::.github/biryani.json is missing on main, or is not valid JSON.'; exit 1
fi
# These end up in a list of commands that Claude may run, so no quotes or commas.
if ! jq -e '(.commands // []) | all(test("^[A-Za-z0-9 _./:@=-]+$"))' "$file" > /dev/null; then
  echo '::error::"commands" in .github/biryani.json may only use letters, digits, spaces and _./:@=-'; exit 1
fi
{
  jq -r '
    "node=\(.node // "")",
    "tools=\((.commands // []) | map(",Bash(\(.))") | join(""))",
    "site=\(.site // "")",
    "live_workflow=\(.live_workflow // "")",
    "note=\(.feedback_note // "Leave out private details." | gsub("\\s+"; " "))",
    "rules<<BIRYANI_END", ((.always_block // [])[] | "- \(gsub("\\s+"; " "))"), "BIRYANI_END"' "$file"
  "$here/policy.sh"
} >> "$GITHUB_OUTPUT"
