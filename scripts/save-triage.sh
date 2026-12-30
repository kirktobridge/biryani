#!/usr/bin/env bash
# Claude runs this once it has sorted your feedback, with nothing to fill in. It saves
# docs/, pushes, opens the pull request and replies on the issue. The mark in that reply
# is what confirm.sh goes by, so only a script can say that feedback is taken care of.
#
# Reads .feedback/reply.md, and when the backlog changed also .feedback/pull-request.md,
# whose first line is the title. .feedback/missed.md says what a review should have caught, and
# ends up in the reply with a mark that score.sh counts. Running it again after a failure is safe.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/branch-names.sh"
fail() { printf 'NOT SAVED: %s\n' "$1" >&2; exit 1; }
cd "$(git rev-parse --show-toplevel)"
repo="repos/$GITHUB_REPOSITORY"
reply=.feedback/reply.md text=.feedback/pull-request.md missed=.feedback/missed.md

branch=$(git branch --show-current)
# The name is auto/triage-ISSUE-RUN: see decide.sh.
if [[ ! "$branch" =~ ^auto/triage-([0-9]+)-([0-9]+)$ || "$(kind_of "$branch")" != triage ]]; then
  fail "this only works on the branch of a run that sorts feedback, not on '$branch'."
fi
issue=${BASH_REMATCH[1]} run=${BASH_REMATCH[2]}
if [[ ! -s "$reply" ]]; then fail "write your reply to the user in $reply first."; fi
if [[ ! -s "$missed" ]]; then fail "write $missed first: what a review of a finished item should have caught, or just the word none."; fi
line='^[-*]? *([A-Z]+-[0-9]+) *\| *(looks|works) *\| *([^|]*[^| ]) *$'
off=$(grep -vE "$line|^[[:space:]]*$|^[Nn]one\.?[[:space:]]*$" "$missed" || true)
if [[ -n "$off" ]]; then fail "each line of $missed is like \"B-12 | looks | the button is huge on a phone\", with looks or works in the middle, or the file just says none. Fix:"$'\n'"$off"; fi

if ! wrong=$("$(dirname "${BASH_SOURCE[0]}")/check-backlog.py"); then
  fail "this isn't the format the loop can read. Fix it and run this again:"$'\n'"$wrong"
fi
git add -A docs
# Only what was committed counts: installing the project can touch other files.
extra=$(git diff --name-only origin/main...HEAD | { grep -v '^docs/' || true; })
if [[ -n "$extra" ]]; then fail "only docs/ may change here. Undo your changes to:"$'\n'"$extra"; fi

url=
if ! git diff --quiet origin/main...HEAD || ! git diff --cached --quiet -- docs; then
  if [[ ! -s "$text" ]]; then fail "the backlog changed, so write the pull request in $text first: the title on the first line, then the text."; fi
  title=$(head -1 "$text" | sed -E 's/^#+ *//')
  if [[ -z "$title" ]]; then fail "the first line of $text is the title, and it is empty."; fi
  if ! git diff --cached --quiet -- docs; then git commit --quiet -m "$title" -- docs; fi
  git push --quiet origin "HEAD:refs/heads/$branch" || fail "GitHub refused the push of $branch."
  url=$(gh api "$repo/pulls?state=all&head=${GITHUB_REPOSITORY%%/*}:$branch" --jq '.[0].html_url // empty')
  if [[ -z "$url" ]]; then
    tail -n +2 "$text" > .feedback/pull-request-text.md
    url=$(gh api "$repo/pulls" -f "title=$title" -f "head=$branch" -f base=main -F body=@.feedback/pull-request-text.md --jq .html_url) ||
      fail "$branch is on GitHub, but the pull request could not be opened. Run this again."
  fi
fi
{
  cat "$reply"
  if [[ -n "$url" ]]; then printf '\n\nSaved in %s.\n' "$url"; else printf '\n\nNothing in the backlog had to change.\n'; fi
  marks=$(tr -d '<>@`' < "$missed" | sed -nE "s/$line/- \\1: \\3 <!-- biryani:missed \\1 \\2 -->/p")
  if [[ -n "$marks" ]]; then printf '\n**The review should have caught this before you did:**\n%s\n' "$marks"; fi
  printf '\n<!-- biryani:sorted %s -->\n' "$run"
} > .feedback/comment.md
gh api "$repo/issues/$issue/comments" -F body=@.feedback/comment.md --silent || fail "couldn't reply on #$issue. Run this again."
echo "SAVED: ${url:-nothing had to change}"
