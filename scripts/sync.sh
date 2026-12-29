#!/usr/bin/env bash
# At the start of a run: brings the files Biryani owns in this project up to date, if
# "auto_update" is on in .github/biryani.json. What it can't or may not change goes in
# one issue for you, which closes by itself once it's sorted out. No Claude.
# VERSION_SHA is the commit of Biryani that this run uses.
set -euo pipefail
if [[ "$PAUSED" == true && "$BY_HAND" != true ]]; then echo 'Paused, so nothing is updated.'; exit 0; fi
repo="repos/$GITHUB_REPOSITORY"
url="https://github.com/$GITHUB_REPOSITORY.git"
project="$RUNNER_TEMP/project"
auto=$(jq -r '.auto_update == true' "$RUNNER_TEMP/settings.json")
g() {
  git -c core.hooksPath=/dev/null -c credential.helper= \
    -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f' "$@"
}

major=$("$BIRYANI/scripts/sync-files.py" --version)
tags=$(git ls-remote --tags "https://github.com/$SHARED_REPO.git" || true)
version=$(awk -v sha="$VERSION_SHA" -v name="^refs/tags/${major}[.][0-9]+$" \
  '$1 == sha && $2 ~ name { sub("refs/tags/", "", $2); v = $2 } END { print v }' <<< "$tags")
version=${version:-${VERSION_SHA:0:7}}

# Nothing else writes this commit, but a merge can land in between. Then try once more.
stale=() problems=
for attempt in 1 2; do
  rm -rf "$project"
  g clone --quiet --depth 1 --branch main "$url" "$project"
  if [[ "$auto" == true ]]; then
    result=$("$BIRYANI/scripts/sync-files.py" "$project" --repo "$GITHUB_REPOSITORY")
  else
    result=$("$BIRYANI/scripts/sync-files.py" "$project" --repo "$GITHUB_REPOSITORY" --check)
  fi
  mapfile -t stale < <(jq -r '.changed[]' <<< "$result")
  problems=$(jq -r '.problems[]' <<< "$result")
  if [[ "$auto" != true || ${#stale[@]} == 0 ]]; then break; fi
  if g -C "$project" add -f -- "${stale[@]}" &&
    g -C "$project" -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
      commit --quiet -m "chore: update Biryani's files to $version" -m "Automatic, because auto_update is on in .github/biryani.json." &&
    g -C "$project" push --quiet "$url" HEAD:refs/heads/main; then
    echo "Updated to Biryani $version: ${stale[*]}" | tee -a "$GITHUB_STEP_SUMMARY"
    stale=()
    break
  fi
done

# What's left for you, one per line.
{
  if (( ${#stale[@]} )); then
    files=$(printf '`%s`, ' "${stale[@]}")
    if [[ "$auto" == true ]]; then
      echo "GitHub refused the automatic update of ${files%, }. A rule on \`main\` may be in the way."
    else
      echo "${files%, } can be updated. Set \`\"auto_update\": true\` in \`.github/biryani.json\`, and the next run does it."
    fi
  fi
  if [[ -n "$problems" ]]; then echo "$problems"; fi
  if ! jq -e '(.checks // []) | length > 0' "$RUNNER_TEMP/settings.json" > /dev/null; then
    echo "\`.github/biryani.json\` has no \`checks\`: the commands that your project's checks run. Without them, a change lands without being tested again when \`main\` has moved since its checks."
  fi
  "$BIRYANI/scripts/check-workflows.py" behind "$BIRYANI" "$project/.github/workflows"
  newest=$(sed -nE 's|.*refs/tags/v([0-9]+)$|\1|p' <<< "$tags" | sort -n | tail -1)
  if (( ${newest:-0} > ${major#v} )); then
    echo "Version \`v$newest\` of Biryani is out. This project stays on \`$major\`, and keeps working, until its workflow files point at the new one."
  fi
} | sed '/^$/d' > "$RUNNER_TEMP/behind.txt"

issues=$(gh api --paginate "$repo/issues?labels=biryani-update&state=all&per_page=100" --jq '.[] | select(.user.login == "github-actions[bot]") | {number, state, body}' | jq -s .)
if [[ ! -s "$RUNNER_TEMP/behind.txt" ]]; then
  # Sorted out. The mark goes too, so that the same thing can be reported again one day.
  for issue in $(jq -r '.[] | select((.body // "") | test("<!-- biryani:behind ")) | .number' <<< "$issues"); do
    gh api -X PATCH "$repo/issues/$issue" -f state=closed -f body='All up to date again.' --silent
  done
  exit 0
fi
sed 's/^/::notice::/' "$RUNNER_TEMP/behind.txt"
mark="<!-- biryani:behind $(sha256sum "$RUNNER_TEMP/behind.txt" | cut -c1-12) -->"
# Already said, even if you closed it: that means you don't want to hear it again.
if jq -e --arg mark "$mark" 'any(.[]; (.body // "") | contains($mark))' <<< "$issues" > /dev/null; then exit 0; fi
{
  echo "@$GITHUB_REPOSITORY_OWNER, the loop still works. These parts of the project are behind Biryani $version:"
  echo
  sed 's/^/- /' "$RUNNER_TEMP/behind.txt"
  printf '\nThe loop may not change workflow files, so those are yours. [These are the current ones](https://github.com/%s/tree/%s/templates/.github/workflows).\n' "$SHARED_REPO" "$VERSION_SHA"
  printf '\nThis closes by itself once it is sorted out. Close it yourself if you want to leave things as they are.\n\n%s\n' "$mark"
} > "$RUNNER_TEMP/behind.md"
open=$(jq -r 'map(select(.state == "open")) | .[0].number // empty' <<< "$issues")
if [[ -n "$open" ]]; then
  gh api -X PATCH "$repo/issues/$open" -F body=@"$RUNNER_TEMP/behind.md" --silent
else
  gh label create biryani-update --repo "$GITHUB_REPOSITORY" --force --color fbca04 --description "Biryani has something newer"
  number=$(gh api "$repo/issues" -f title='This project is behind Biryani' -F body=@"$RUNNER_TEMP/behind.md" \
    -f 'labels[]=biryani-update' -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --jq .number)
  # Locked issues still take comments from you, but not from strangers.
  gh api -X PUT "$repo/issues/$number/lock" --silent
fi
