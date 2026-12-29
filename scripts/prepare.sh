#!/usr/bin/env bash
# Gets the project ready for Claude: the right branch, the feedback to read, and
# whatever "setup" in .github/biryani.json installs.
set -e
if [[ "$MODE" == new || "$MODE" == triage ]]; then git switch -c "$BRANCH"; fi
source "$BIRYANI/scripts/backlog-git.sh"
# Work that already has a branch gets the newest main first. Claude may not run "git
# merge" itself, so what clashes is left in the files for it to sort out. Rows next to
# each other in the backlog don't clash.
merge_main() {
  backlog_git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    merge --no-edit origin/main
}
clash=no
if [[ "$MODE" == fix || "$MODE" == resume ]] && ! merge_main; then
  git rev-parse --quiet --verify MERGE_HEAD > /dev/null # anything but a clash is a failure
  clash=yes
  git merge --abort # half-merged files could break the installation below
fi
echo "start=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
if [[ "$MODE" == triage || "$MODE" == ask ]]; then
  mkdir -p .feedback
  echo '.feedback/' >> .git/info/exclude
fi
if [[ "$MODE" == ask ]]; then
  cp "$RUNNER_TEMP"/{shipped.md,notes.md,open.tsv} .feedback/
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
# Did something this item needs ship after its plan was written? Only a hint, so never a
# reason to stop.
if [[ "$MODE" == new ]]; then
  if reread=$("$BIRYANI/scripts/backlog.py" reread ${ITEM:+"$ITEM"}) && [[ -n "$reread" ]]; then
    end="end-$RANDOM$RANDOM"
    printf 'reread<<%s\n%s\n\n%s\n%s\n' "$end" "$reread" "So read what those became first, in the code and in their plans, and then reread this plan against it. Where the two don't fit, go by what is there now, and correct the plan. If that leaves open what the user wants, ask under \"Needs you\" instead of guessing." "$end" >> "$GITHUB_OUTPUT"
    echo "::notice::${reread//$'\n'/ }"
  fi
fi
jq -r '(.setup // [])[]' "$RUNNER_TEMP/settings.json" > "$RUNNER_TEMP/setup.sh"
bash -e "$RUNNER_TEMP/setup.sh"
if [[ $clash == yes ]]; then
  merge_main || true
  # So that save-work.sh can tell whether Claude got to it.
  git diff HEAD | git hash-object --stdin > "$RUNNER_TEMP/clash"
  echo "::notice::main clashes with this branch in: $(git diff --name-only --diff-filter=U | paste -sd ' ')"
fi
# Claude's access to GitHub lasts one hour, so its steps stop at 50 minutes.
echo "wrap_up=$(date -u -d "+$((10#$MINUTES * 4 / 5)) minutes" +%H:%M)" >> "$GITHUB_OUTPUT"
