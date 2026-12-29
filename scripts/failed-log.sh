#!/usr/bin/env bash
# Before Claude fixes a pull request: puts the end of each failed check's log in
# .feedback/failed-checks.md. Claude isn't allowed to fetch it, and without it a check that
# only fails on GitHub was started again and again. SHA is the commit that failed.
set -euo pipefail
repo="repos/$GITHUB_REPOSITORY"
file=.feedback/failed-checks.md
mkdir -p .feedback
if ! grep -qxF '.feedback/' .git/info/exclude 2> /dev/null; then echo '.feedback/' >> .git/info/exclude; fi
rm -f "$file"
# The verdict isn't a check: what it said is in the review comment.
jobs=$(gh api "$repo/commits/$SHA/check-runs?per_page=100" --jq '.check_runs[] | select(.app.slug == "github-actions" and
  (.conclusion | IN("failure", "timed_out")) and (.name | test("(^|/ )(review|verdict)$") | not)) | "\(.id) \(.name)"')
while read -r id name; do
  if [[ -z "$id" ]]; then continue; fi
  # A newer gh refuses text with colors in it unless told otherwise. An older one doesn't know that flag.
  if ! gh api --allow-escape-sequences "$repo/actions/jobs/$id/logs" > "$RUNNER_TEMP/job.log" 2> /dev/null &&
     ! gh api "$repo/actions/jobs/$id/logs" > "$RUNNER_TEMP/job.log"; then
    echo "::warning::Could not get the log of $name."
    printf '# %s failed\n\nIts log could not be fetched.\n\n' "$name" >> "$file"; continue
  fi
  {
    printf '# %s failed. The end of its log on GitHub:\n\n' "$name"
    # Without colors and times, and up to the step that failed: what follows only cleans up.
    tr -d '\r' < "$RUNNER_TEMP/job.log" |
      sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g; s/^\xef?\xbb?\xbf?[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z //' |
      awk '!done { print } /^##\[error\]Process completed with exit code/ { done = 1 }' > "$RUNNER_TEMP/job.txt"
    tail -n 300 "$RUNNER_TEMP/job.txt" | tail -c 30000 | sed 's/^/    /'
    echo
  } >> "$file"
done <<< "$jobs"
if [[ -s "$file" ]]; then echo "For Claude: $(grep '^# ' "$file" | paste -sd ' ')"; else echo 'No failed checks.'; fi
