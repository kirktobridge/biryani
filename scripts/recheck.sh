#!/usr/bin/env bash
# For a pull request that passed, while main moved: runs the project's checks again, on the
# newest main and the change together, and lands it. No Claude. merge.sh asks for this
# with a mark in a comment, and decide.sh starts it. Run it in a checkout of the project.
#
#   SEEN     the main that compare-ideas.sh compared its new items with, if it had to
#   RESULT   what Claude said about them
set -euo pipefail
settings="$RUNNER_TEMP/settings.json"
jq -r '(.setup // [])[]' "$settings" > "$RUNNER_TEMP/setup.sh"
jq -r '(.checks // [])[]' "$settings" > "$RUNNER_TEMP/checks.sh"
if [[ ! -s "$RUNNER_TEMP/checks.sh" ]]; then
  echo '::warning::.github/biryani.json has no list of "checks", so this lands without checking again.'
  export UNTESTED=ok
fi
# Without an answer it doesn't land. That counts as a failed run, so it can't go on unseen.
if [[ -n "${SEEN:-}" ]]; then
  if ! jq -e '.same | arrays' <<< "${RESULT:-null}" > "$RUNNER_TEMP/same.json"; then
    echo "::error::Claude didn't finish comparing the new items with what landed in the meantime."; exit 1
  fi
  export SAME="$RUNNER_TEMP/same.json"
fi

tested=
for _ in 1 2 3; do
  status=0
  commit=$(TESTED=$tested TESTED_FROM="$PWD/.git" "$BIRYANI/scripts/land.sh") || status=$?
  case $status in
    0) MERGED=$commit "$BIRYANI/scripts/landed.sh"
      echo "Checked #$PR again together with the newest main, and merged it." | tee -a "$GITHUB_STEP_SUMMARY"
      echo carry_on=yes >> "$GITHUB_OUTPUT"; exit 0 ;;
    2) "$BIRYANI/scripts/send-back.sh" "It passed, but it can't be merged like this. $(cat "$RUNNER_TEMP/why.txt")"
      echo carry_on=yes >> "$GITHUB_OUTPUT"; exit 0 ;;
    4) "$BIRYANI/scripts/on-hold.sh"; exit 0 ;;
    5) echo "::notice::More items landed on main, so the next run compares those first."
      echo carry_on=yes >> "$GITHUB_OUTPUT"; exit 0 ;;
    3) ;;
    *) echo "::error::Could not merge #$PR."; exit 1 ;;
  esac
  git fetch --quiet "$RUNNER_TEMP/merge" refs/heads/combined
  git checkout --quiet --force --detach FETCH_HEAD
  git clean -fdq
  # The project's own code runs here, so it doesn't get the key to GitHub.
  env -u GH_TOKEN bash -e "$RUNNER_TEMP/setup.sh"
  while IFS= read -r check <&3; do
    echo "::group::$check"
    if ! env -u GH_TOKEN -u GITHUB_OUTPUT -u GITHUB_ENV -u GITHUB_PATH timeout 20m bash -c "$check" < /dev/null > "$RUNNER_TEMP/check.log" 2>&1; then
      cat "$RUNNER_TEMP/check.log"; echo '::endgroup::'
      # ~~~~ and not ```: what a check prints can have that in it.
      "$BIRYANI/scripts/send-back.sh" "It passed by itself, but \`main\` has moved, and together they fail \`$check\`:

~~~~
$(tail -c 3000 "$RUNNER_TEMP/check.log" | sed 's/\x1b\[[0-9;]*[A-Za-z]//g')
~~~~"
      echo carry_on=yes >> "$GITHUB_OUTPUT"; exit 0
    fi
    cat "$RUNNER_TEMP/check.log"; echo '::endgroup::'
  done 3< "$RUNNER_TEMP/checks.sh"
  tested=$commit
done
echo "::notice::main keeps moving, so #$PR waits for the next run."
