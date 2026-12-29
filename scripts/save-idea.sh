#!/usr/bin/env bash
# Saves a chat's change to the backlog: names the branch, pushes it and opens the pull
# request, so that no chat has to pick a name. Run it inside the project's folder:
#
#   save-idea.sh [--draft] [--seen COMMIT] TOPIC COMMIT_MESSAGE_FILE PULL_REQUEST_TEXT_FILE
#
# TOPIC is a few plain words with dashes, such as calendar-rows. The first line of the
# commit message is also the pull request's title. --draft holds the change back: the
# loop leaves it alone until the owner marks the pull request as ready. --seen says that the
# new items were compared with everything on main up to that commit. It tells you when to.
# It takes everything that differs from main, committed or not, and puts it on the
# newest main. Running it again after a failure is safe.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/branch-names.sh"
source "$(dirname "${BASH_SOURCE[0]}")/backlog-git.sh"
fail() { printf 'NOT SAVED: %s\n' "$1" >&2; exit 1; }

draft=false seen=
while [[ "${1:-}" == --* ]]; do
  case $1 in
    --draft) draft=true; shift ;;
    --seen) seen=${2:-}; shift $(( $# > 1 ? 2 : 1 )) ;;
    *) fail "there is no option $1." ;;
  esac
done
if [[ $# != 3 ]]; then fail 'usage: save-idea.sh [--draft] [--seen COMMIT] TOPIC COMMIT_MESSAGE_FILE PULL_REQUEST_TEXT_FILE'; fi
topic=$1
if [[ ! "$topic" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ || ${#topic} -gt 40 ]]; then
  fail "\"$topic\" can't be a topic. Use at most 40 lowercase letters, digits and dashes, such as calendar-rows."
fi
for file in "$2" "$3"; do
  if [[ ! -s "$file" ]]; then fail "$file is missing or empty."; fi
done
message=$(realpath "$2") text=$(realpath "$3")
title=$(head -1 "$message")
if [[ -z "$title" ]]; then fail 'the first line of the commit message is empty.'; fi
branch="auto/${CHAT_KINDS[0]}-$topic"

cd "$(git rev-parse --show-toplevel)"
repo=$(git remote get-url origin | sed -E 's#(\.git)?/*$##; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
git fetch -q origin +refs/heads/main:refs/remotes/origin/main || fail "couldn't get the newest main from GitHub."
base=$(git merge-base HEAD origin/main) || fail 'this folder has no history in common with main. Start again from origin/main.'

# Everything that differs from main, whether it's committed, changed or new.
files=$({ git diff --name-only --no-renames "$base"; git ls-files --others --exclude-standard; } | sort -u)
if [[ -z "$files" ]]; then fail 'nothing differs from main.'; fi
extra=$(not_backlog <<< "$files")
if [[ -n "$extra" ]]; then
  fail "only the backlog and docs/plans/ can be saved this way. Take these out first:"$'\n'"$extra"
fi

# Put the change on the newest main, without touching the folder yet.
index=$(mktemp -d)
trap 'rm -rf "$index"' EXIT
GIT_INDEX_FILE="$index/index" git read-tree HEAD
GIT_INDEX_FILE="$index/index" git add -A
# Git skips these without a word, and then a plan links to pictures that aren't there.
ignored=$(GIT_INDEX_FILE="$index/index" git ls-files --others --ignored --exclude-standard -- docs/plans | { grep -v '\(^\|/\)\.DS_Store$' || true; })
if [[ -n "$ignored" ]]; then
  fail "the project's .gitignore leaves these out: commit them with \"git add -f\" if they belong to it, or move them out of docs/plans."$'\n'"$(head -10 <<< "$ignored")"
fi
mine=$(git commit-tree "$(GIT_INDEX_FILE="$index/index" git write-tree)" -p "$base" -m mine)
ids() { git show "$1:docs/BACKLOG.md" | grep -oE '^\| *B-[0-9]+' | tr -d '| ' | sort -u; }
taken=$(comm -12 <(comm -13 <(ids "$base") <(ids "$mine")) <(comm -13 <(ids "$base") <(ids origin/main)))
if [[ -n "$taken" ]]; then fail "main already uses ${taken//$'\n'/, }. Take the next free ID, and run this again."; fi
if ! merged=$(backlog_git merge-tree --write-tree origin/main "$mine"); then
  fail 'main changed the same item or the same lines. Start again from origin/main, make the change there, and run this again.'
fi
# One file per item: would it land like this? The numbers are only given out when it does.
if ! wrong=$(CHAT=yes "$(dirname "${BASH_SOURCE[0]}")/backlog.py" land "$merged" origin/main "$mine" 2>&1 > /dev/null); then
  fail "$wrong"$'\n'"Sort that out and run this again."
fi
# Did someone else just save the same idea? Only the chat can tell.
if ! seen=$(git rev-parse --quiet --verify "${seen:-$base}^{commit}") || ! git merge-base --is-ancestor "$seen" origin/main; then seen=$base; fi
news=$("$(dirname "${BASH_SOURCE[0]}")/backlog.py" news "$seen" origin/main "$mine")
if [[ -n "$news" ]]; then
  fail "other items landed on main while you were talking. Compare them with yours by meaning:"$'\n\n'"$news"$'\n\n'"If one is the same idea, or changes yours, sort that out with the user first. If not, run this again with this in front: --seen $(git rev-parse --short=12 origin/main)"
fi
if ! wrong=$(git show "$merged:docs/BACKLOG.md" | "$(dirname "${BASH_SOURCE[0]}")/check-backlog.py" -); then
  fail "this isn't the format the loop can read. Fix it and run this again:"$'\n'"$wrong"
fi
for plan in $(git diff --name-only --diff-filter=A --no-renames origin/main "$merged" -- docs/plans); do
  if [[ "$plan" =~ /plan-([0-9]+)- ]] &&
    (( $(git ls-tree --name-only "$merged" docs/plans/ | grep -c "/plan-${BASH_REMATCH[1]}-") > 1 )); then
    fail "main already has a plan ${BASH_REMATCH[1]}. Take the next free number, and run this again."
  fi
done
sign=()
if [[ "$(git config --type=bool commit.gpgsign || true)" == true ]]; then sign=(-S); fi
commit=$(git commit-tree ${sign[@]+"${sign[@]}"} "$merged" -p origin/main -F "$message")

# Is it there already, from an earlier try?
change() { git diff "$1^" "$1" | git patch-id --stable | cut -d' ' -f1; }
there=$(git ls-remote origin "refs/heads/$branch" | cut -f1) || fail "couldn't reach GitHub."
if [[ -n "$there" ]]; then
  git fetch -q origin "$there"
  if [[ "$(change "$there")" != "$(change "$commit")" ]]; then
    fail "$branch already exists with something else in it. Use another topic. To change what you saved there before, push to that branch."
  fi
  commit=$there
else
  git push -q origin "$commit:refs/heads/$branch" || fail "GitHub refused $branch. Tell the user: the change exists only in this chat."
fi
# Everything is in that commit, so the folder can move to it.
git checkout -q -f -B "$branch" "$commit"

half() { printf 'HALF SAVED: %s is on GitHub, but without a pull request the loop does nothing with it. Run this again.\n' "$branch" >&2; exit 1; }
url=$(gh api "repos/$repo/pulls?state=all&head=${repo%%/*}:$branch" --jq '.[0].html_url // empty') || half
if [[ -z "$url" ]]; then
  url=$(gh api "repos/$repo/pulls" -f "title=$title" -f "head=$branch" -f base=main -F "draft=$draft" -F "body=@$text" --jq .html_url) || half
fi
if [[ -z "$url" ]]; then half; fi
echo "SAVED: $url"
if git cat-file -e HEAD:docs/backlog/ORDER.md 2> /dev/null; then echo 'New items get their number when this is merged. It shows up in a comment there.'; fi
