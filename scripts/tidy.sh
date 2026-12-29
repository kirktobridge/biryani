#!/usr/bin/env bash
# At the start of a run: makes sure that the backlog on main adds up, also after someone
# merged by hand. "backlog": "files" in .github/biryani.json turns the table into one file
# per item, and taking that out turns it back. That waits until no work is open, because
# that work still has the old format. No Claude.
set -euo pipefail
if [[ "$PAUSED" == true && "$BY_HAND" != true ]]; then echo 'Paused, so nothing is changed.'; exit 0; fi
repo="repos/$GITHUB_REPOSITORY"
url="${PROJECT_URL:-https://github.com/$GITHUB_REPOSITORY.git}"
project="$RUNNER_TEMP/tidy"
g() {
  git -c core.hooksPath=/dev/null -c credential.helper= \
    -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f' \
    -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' "$@"
}
want=$(jq -r '.backlog // "table"' "$RUNNER_TEMP/settings.json")

work_open() {
  local open branch
  open=$(gh api --paginate "$repo/pulls?state=open&per_page=100" --jq \
    '.[] | select((.head.ref | startswith("auto/")) and .draft != true) | .number' | head -1)
  if [[ -n "$open" ]]; then echo "#$open"; return; fi
  for branch in $(gh api --paginate "$repo/git/matching-refs/heads/auto/run-" --jq '.[].ref | sub("^refs/heads/"; "")'); do
    if [[ "$(gh api "$repo/pulls?state=all&head=$GITHUB_REPOSITORY_OWNER:$branch" --jq length)" == 0 ]]; then echo "$branch"; return; fi
  done
}

for _ in 1 2 3; do
  rm -rf "$project"
  g clone --quiet --no-checkout --branch main "$url" "$project"
  cd "$project"
  has=table
  if git cat-file -e HEAD:docs/backlog/ORDER.md 2> /dev/null; then has=files; fi
  if [[ "$has" == table && "$want" == table ]]; then exit 0; fi
  what=tidy message='docs: bring the backlog page up to date'
  if [[ "$has" != "$want" ]]; then
    busy=$(work_open)
    if [[ -n "$busy" ]]; then
      echo "::notice::The backlog changes its format once $busy is finished."
      if [[ "$has" == table ]]; then exit 0; fi
    elif [[ "$want" == files ]]; then what=convert message='docs: one file per backlog item'
    else what=back message='docs: the backlog is one table again'; fi
  fi
  if ! tree=$("$BIRYANI/scripts/backlog.py" "$what" HEAD 2> "$RUNNER_TEMP/why.txt"); then
    echo "::error::The backlog on main has to be fixed first. $(paste -sd ' ' "$RUNNER_TEMP/why.txt")"; exit 1
  fi
  if [[ "$tree" == "$(git rev-parse 'HEAD^{tree}')" ]]; then exit 0; fi
  commit=$(g commit-tree "$tree" -p HEAD -m "$message" -m 'Automatic, by a script.')
  if g push --quiet "$url" "$commit:refs/heads/main"; then
    echo "$message" | tee -a "$GITHUB_STEP_SUMMARY"
    echo "sha=$commit" >> "$GITHUB_OUTPUT"
    exit 0
  fi
done
echo '::error::GitHub refused the push to main.'; exit 1
