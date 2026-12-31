#!/usr/bin/env bash
# The end of a chat about a UAT or a question issue: says on the issue what came of it, so that
# the loop doesn't sort the same feedback again. Run it inside the project's folder:
#
#   finish-talk.sh ISSUE all|PARTS PULL_REQUEST_LINK|nothing NOTE_FILE MISSED_FILE
#
# all: everything in the issue is settled, so it's marked as sorted and closed. PARTS: only these
# are, such as 1,3 for cases or B-12 for questions. The issue stays open, and once the user
# closes it, the loop sorts the rest. The link is the one save-idea.sh printed. "nothing" means
# that nothing in the backlog had to change. MISSED_FILE is explained in missed.sh.
# Running it again after a failure is safe.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$here/branch-names.sh"
source "$here/missed.sh"
fail() { printf 'NOT FINISHED: %s\n' "$1" >&2; exit 1; }

if [[ $# != 5 ]]; then fail 'usage: finish-talk.sh ISSUE all|PARTS PULL_REQUEST_LINK|nothing NOTE_FILE MISSED_FILE'; fi
issue=${1#\#} parts=$2 saved=$3 note=$4 missed=$5
if [[ ! "$issue" =~ ^[0-9]+$ ]]; then fail "\"$1\" isn't the number of an issue."; fi
if [[ ! "$parts" =~ ^(all|([0-9]+|[A-Z]+-[0-9]+)(,([0-9]+|[A-Z]+-[0-9]+))*)$ ]]; then
  fail "say all, or which parts are settled, such as 1,3 or B-12. Not \"$parts\"."
fi
if [[ ! -s "$note" ]]; then fail "write what came of the talk in $note first."; fi
wrong=$(missed_problem "$missed")
if [[ -n "$wrong" ]]; then fail "$wrong"; fi

origin=$(git remote get-url origin | sed -E 's#(\.git)?/*$##; s#^.*[:/]([^/:]+/[^/]+)$#\1#')
repo="repos/$origin"
info=$(gh api "$repo/issues/$issue") || fail "couldn't read #$issue."
if ! jq -e '.user.login == "github-actions[bot]" and any(.labels[]; .name == "one-item")' <<< "$info" > /dev/null; then
  fail "#$issue isn't a UAT or a question issue."
fi
if [[ "$parts" != all ]]; then
  body=$(jq -r '.body // ""' <<< "$info")
  for part in ${parts//,/ }; do
    if ! grep -qE "^(### $part\. |\*\*$part: )" <<< "$body"; then fail "#$issue has no part $part."; fi
  done
fi

if [[ "$saved" == nothing ]]; then
  base=$(git merge-base HEAD origin/main) || fail 'this folder has no history in common with main.'
  left=$({ git -C "$(git rev-parse --show-toplevel)" diff --name-only "$base"; git ls-files --others --exclude-standard --full-name :/; } | sort -u | in_backlog)
  if [[ -n "$left" ]]; then fail "the backlog did change here. Save it with save-idea.sh and give its link instead of nothing:"$'\n'"$left"; fi
else
  if [[ "$saved" != "https://github.com/$origin/pull/"* || ! "${saved##*/}" =~ ^[0-9]+$ ]]; then
    fail "\"$saved\" isn't a pull request of $origin. Use the link that save-idea.sh printed after SAVED:"
  fi
  pull=$(gh api "$repo/pulls/${saved##*/}") || fail "couldn't read $saved."
  if ! is_chat_kind "$(kind_of "$(jq -r .head.ref <<< "$pull")")"; then fail "$saved wasn't made by save-idea.sh, so the loop won't pick it up."; fi
  if ! jq -e '.state == "open" or .merged_at != null' <<< "$pull" > /dev/null; then fail "$saved was closed without merging, so nothing is saved."; fi
fi

text=$(
  echo '**From a chat with Claude:**'; echo
  printf %s "$(cat "$note")"
  if [[ "$saved" == nothing ]]; then printf '\n\nNothing in the backlog had to change.\n'; else printf '\n\nSaved in %s.\n' "$saved"; fi
  missed_marks "$missed"
  if [[ "$parts" != all ]]; then printf '\nThis settles %s. The rest is still yours to judge: close this issue when you are done.\n' "${parts//,/, }"; fi
  printf '\n<!-- biryani:talked %s -->' "$parts"
)
# Is it there already, from an earlier try?
said=$(gh api --paginate "$repo/issues/$issue/comments?per_page=100" --jq '.[] | .body | @json') || fail "couldn't read the comments on #$issue."
if ! jq -e --arg text "$text" 'select(gsub("\r"; "") == $text)' <<< "$said" > /dev/null; then
  gh api "$repo/issues/$issue/comments" -f "body=$text" --silent || fail "couldn't comment on #$issue."
fi
if [[ "$parts" != all ]]; then echo "DONE: #$issue says that $parts is settled, and stays open for the rest."; exit 0; fi
# The label comes first: closing starts a run, and that sorts whatever has no label.
gh api "$repo/issues/$issue/labels" -f 'labels[]=triaged' --silent || fail "couldn't mark #$issue as sorted, so it's still open."
gh api -X PATCH "$repo/issues/$issue" -f state=closed --silent || fail "#$issue is marked as sorted, but couldn't be closed."
echo "DONE: #$issue is marked as sorted and closed."
