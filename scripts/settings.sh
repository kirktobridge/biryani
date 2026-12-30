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
if ! jq -e '(.checks // []) | type == "array" and all(type == "string" and test("^[^\n]*[^[:space:]][^\n]*$"))' "$file" > /dev/null; then
  echo '::error::"checks" in .github/biryani.json must be a list of commands.'; exit 1
fi
if ! jq -e '[.review_criteria // [], .review_notes // []] | all(type == "array" and all(type == "string"))' "$file" > /dev/null; then
  echo '::error::"review_criteria" and "review_notes" in .github/biryani.json must each be a list of sentences.'; exit 1
fi
if ! jq -e '(.backlog // "table") | IN("table", "files")' "$file" > /dev/null; then
  echo '::error::"backlog" in .github/biryani.json is "files" or "table".'; exit 1
fi
{
  jq -r '
    "node=\(.node // "")",
    "site=\(.site // "")",
    "live_workflow=\(.live_workflow // "")",
    "note=\(.feedback_note // "Leave out private details." | gsub("\\s+"; " "))",
    "rules<<BIRYANI_END", ((.always_block // [])[] | "- \(gsub("\\s+"; " "))"), "BIRYANI_END",
    "criteria<<BIRYANI_END", ((.review_criteria // []) + (.review_notes // []) | .[] | "- \(gsub("\\s+"; " "))"), "BIRYANI_END",
    "numbered<<BIRYANI_END", ((.review_criteria // []) + (.review_notes // []) | to_entries[] | "\(.key + 1). \(.value | gsub("\\s+"; " "))"), "BIRYANI_END",
    "send_back=\(.review_criteria // [] | length)"' "$file"
  # What Claude may do by itself while it builds, plus the project's own commands.
  tools='Skill,Edit,Write,Bash(date:*),Bash(git add:*),Bash(git commit:*),Bash(git push -u origin HEAD),Bash(git push origin HEAD)'
  tools+=',Bash(gh pr create:*),Bash(gh pr view:*),Bash(gh pr comment:*),Bash(gh issue comment:*)'
  tools+=",Bash($here/save-triage.sh),Bash($here/check-uat.sh)"
  # Biryani's own script, so every project with a list of screens has it. See the loop:ship skill.
  tools+=$(jq -r 'if .screens then ",Bash(node .github/biryani/screens.cjs --compare)" else "" end' "$file")
  tools+=$(jq -r '(.commands // []) | map(",Bash(\(.))") | join("")' "$file")
  never='Bash(gh pr merge:*),Bash(git push --force:*),Bash(git push -f:*),Bash(git push origin main:*),Bash(git push origin HEAD:main)'
  printf 'claude_args<<BIRYANI_END\n--model opus\n--max-turns 250\n--allowedTools "%s"\n--disallowedTools "%s"\nBIRYANI_END\n' "$tools" "$never"
  "$here/policy.sh"
} >> "$GITHUB_OUTPUT"
