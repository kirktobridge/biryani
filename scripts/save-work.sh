#!/usr/bin/env bash
# Keeps unfinished work, however Claude's step ended: finished, timed out, out of
# usage, crashed or cancelled. Uses the job's own token, which outlasts Claude's.
set -e
url="https://github.com/$GITHUB_REPOSITORY.git"
g() {
  git -c core.hooksPath=/dev/null -c http.https://github.com/.extraheader= -c credential.helper= \
    -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f' "$@"
}
if [[ "$MODE" != fix ]]; then
  opened=$(gh api "repos/$GITHUB_REPOSITORY/pulls?state=all&head=$GITHUB_REPOSITORY_OWNER:$BRANCH" --jq length)
  if [[ "$opened" != 0 ]]; then echo 'Finished: it has a pull request.'; exit 0; fi
  message="wip: end of shift (run $GITHUB_RUN_ID)"
else
  message="wip: unfinished fix (run $GITHUB_RUN_ID)"
fi
# Only the clash with main that prepare.sh left, which the next run finds again by itself.
if [[ -f "$RUNNER_TEMP/clash" ]] && git rev-parse --quiet --verify MERGE_HEAD > /dev/null &&
  [[ "$(git diff HEAD | git hash-object --stdin)" == "$(< "$RUNNER_TEMP/clash")" ]]; then
  echo 'Nothing new to save.'; exit 0
fi
note="Saved automatically because the run ended first. The commits before this say what's done."
if [[ -n "$(git ls-files --unmerged)" ]]; then note="$note Cut off while merging: some files still have conflict markers."; fi
remote=$(g ls-remote "$url" "refs/heads/$BRANCH" | cut -f1)
# A finished, pushed fix. Saving a stray file on top would make GitHub hold its checks.
if [[ "$MODE" == fix && "${FIX_RESULT:-}" == success && "$remote" == "$(git rev-parse HEAD)" && "$remote" != "$START" ]] &&
  git diff --quiet HEAD && [[ -n "$(git ls-files --others --exclude-standard)" ]]; then
  echo "::warning::Left out of the fix: $(git ls-files --others --exclude-standard | head -5 | paste -sd ' ')"; exit 0
fi
g add -A
if g diff --cached --quiet; then
  if [[ "$MODE" == fix && "$remote" == "$(git rev-parse HEAD)" ]]; then echo 'Everything is pushed.'; exit 0; fi
  # In a fix, an empty commit counts: Claude makes one to start the checks again.
  if git diff --quiet "$START" HEAD && [[ "$MODE" != fix || "$(git rev-parse HEAD)" == "$START" ]]; then echo 'Nothing new to save.'; exit 0; fi
fi
g commit --quiet --no-verify --allow-empty -m "$message" -m "$note"
if ! g push "$url" "HEAD:refs/heads/$BRANCH"; then
  # Claude rewrote commits it had already pushed. Keep both versions.
  g push "$url" "HEAD:refs/heads/auto/saved-$GITHUB_RUN_ID"
  echo "::warning::Saved to auto/saved-$GITHUB_RUN_ID, because $BRANCH had moved on."
  exit 1
fi
echo "Saved unfinished work to $BRANCH." | tee -a "$GITHUB_STEP_SUMMARY"
echo saved=yes >> "$GITHUB_OUTPUT"
