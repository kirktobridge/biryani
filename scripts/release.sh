#!/usr/bin/env bash
# Moves the version label, such as v1, that projects point at. Started by the Release
# button (release.yml), in a full checkout of main.
#   VERSION empty: releases this commit as the next v1.N, and moves v1 to it
#   VERSION=v1.N:  moves v1 back (or forward again) to that release
# It refuses if any project on that label would need to change its workflow files.
set -euo pipefail
repo="repos/$GITHUB_REPOSITORY"
work=$(mktemp -d)
say() { echo "$1" | tee -a "$GITHUB_STEP_SUMMARY"; }
refuse() { echo "::error::$1"; echo "**Not released.** $1" >> "$GITHUB_STEP_SUMMARY"; exit 1; }
unpack() { mkdir -p "$2"; git archive "$1" | tar -x -C "$2"; }
commit_of() { git rev-parse --quiet --verify "refs/tags/$1^{commit}" || true; }

if [[ -n "$VERSION" ]]; then
  if [[ ! "$VERSION" =~ ^v[0-9]+\.[0-9]+$ ]]; then refuse "\"$VERSION\" is not a release, such as v1.2."; fi
  target=$(commit_of "$VERSION")
  if [[ -z "$target" ]]; then refuse "There is no release $VERSION. There are: $(git tag --list 'v*.*' --sort=-v:refname | head -10 | paste -sd ' ')"; fi
  major=${VERSION%.*}
else
  target=$GITHUB_SHA
  major=$(scripts/sync-files.py --version)
fi
unpack "$target" "$work/new"
before=$(commit_of "$major")
previous=()
if [[ -n "$before" ]]; then unpack "$before" "$work/old"; previous=(--previous "$work/old"); fi

# The promise: moving a label never needs a change to a project's workflow files.
broken=
check() { # name, folder with workflow files. Returns 2 if nothing there runs on this label.
  local found status=0
  found=$(python3 scripts/check-workflows.py breaks "$work/new" "$2" ${previous[@]+"${previous[@]}"}) || status=$?
  if [[ $status == 1 && -z "$found" ]] || (( status > 2 )); then refuse "The check itself failed on $1."; fi
  if [[ $status == 1 ]]; then broken+=$(sed "s|^|- $1: |" <<< "$found")$'\n'; fi
  if [[ $status == 2 ]]; then return 2; fi
}
if [[ ! -d "compat/$major" ]]; then refuse "compat/$major is missing, so there is nothing to check $major against."; fi
for folder in "compat/$major"/*/; do
  check "the copy in $folder" "$folder" || refuse "Nothing in $folder runs on $major, so it checks nothing."
done
check 'the templates' "$work/new/templates/.github/workflows" || refuse 'The templates do not point at a version.'
# The copies can be out of date, so look at the real projects too.
for project in $(jq -r '.projects | keys[]' policy.json); do
  if ! GIT_TERMINAL_PROMPT=0 git clone --quiet --depth 1 "https://github.com/$project.git" "$work/live/$project"; then
    if [[ ! -d "compat/$major/${project#*/}" ]]; then refuse "Could not read $project, and there is no copy of its workflow files in compat/$major."; fi
    echo "::warning::Could not read $project, so only the copy in compat/$major was checked."
    continue
  fi
  check "$project" "$work/live/$project/.github/workflows" || say "$project doesn't point at $major, so this doesn't reach it."
done
if [[ -n "$broken" ]]; then
  printf '%s' "$broken"
  printf '**Projects would stop running:**\n\n%s\n' "$broken" >> "$GITHUB_STEP_SUMMARY"
  if [[ -n "$VERSION" ]]; then refuse "$major can't go back to $VERSION, because projects already use something newer."; fi
  refuse "This needs changes in the projects, so it can't be $major. Undo that part, or make it v$((${major#v} + 1))."
fi

# Every release also keeps a label of its own, so there is always a way back.
name=$(git tag --points-at "$target" --list "$major.*" --sort=-v:refname | head -1)
if [[ -z "$name" ]]; then
  last=$(git tag --list "$major.*" --sort=-v:refname | head -1)
  if [[ -n "$last" ]]; then name="$major.$((${last##*.} + 1))"; else name="$major.0"; fi
  gh api "$repo/git/refs" -f "ref=refs/tags/$name" -f "sha=$target" --silent
fi
if [[ "$before" == "$target" ]]; then say "$major is already at $name. Nothing changed."; exit 0; fi
if [[ -z "$before" ]]; then
  gh api "$repo/git/refs" -f "ref=refs/tags/$major" -f "sha=$target" --silent
else
  gh api -X PATCH "$repo/git/refs/tags/$major" -f "sha=$target" -F force=true --silent
fi
was=
if [[ -n "$before" ]]; then was=$(git tag --points-at "$before" --list "$major.*" --sort=-v:refname | head -1); fi
say "**$major is now $name**${was:+ (it was $was)}. Projects pick it up on their next run."
if [[ -n "$was" ]]; then
  say "To undo this: run Release again and fill in \`$was\`."
  if [[ -z "$VERSION" ]]; then printf '\nWhat changed:\n\n%s\n' "$(git log --no-merges --format='- %s' "$before..$target")" | tee -a "$GITHUB_STEP_SUMMARY"; fi
fi
