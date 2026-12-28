#!/usr/bin/env bash
# Gets the project ready for Claude: the right branch, the feedback to read, and
# whatever "setup" in .github/biryani.json installs.
set -e
if [[ "$MODE" == new || "$MODE" == triage ]]; then git switch -c "$BRANCH"; fi
echo "start=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
if [[ "$MODE" == triage || "$MODE" == ask ]]; then
  mkdir -p .feedback
  echo '.feedback/' >> .git/info/exclude
fi
if [[ "$MODE" == ask ]]; then
  cp "$RUNNER_TEMP"/{shipped.md,notes.md,open.tsv,said.md} .feedback/
  exit 0
fi
if [[ "$MODE" == triage ]]; then
  mv "$RUNNER_TEMP/feedback.md" "$RUNNER_TEMP/question.md" .feedback/
  # Screenshots pasted into the comments.
  n=0
  for url in $(grep -oE 'https://github\.com/user-attachments/assets/[0-9a-f-]+' <(cat .feedback/feedback.md .feedback/question.md) | sort -u | head -20); do
    n=$((n + 1))
    curl -sfL --max-time 30 --max-filesize 20000000 -o ".feedback/image-$n.png" "$url" || echo "::warning::Could not fetch $url"
  done
fi
jq -r '(.setup // [])[]' "$RUNNER_TEMP/settings.json" > "$RUNNER_TEMP/setup.sh"
bash -e "$RUNNER_TEMP/setup.sh"
# Claude's access to GitHub lasts one hour, so its steps stop at 50 minutes.
echo "wrap_up=$(date -u -d "+$((10#$MINUTES * 4 / 5)) minutes" +%H:%M)" >> "$GITHUB_OUTPUT"
