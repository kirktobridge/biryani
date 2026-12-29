#!/usr/bin/env bash
# Run in the project's folder. Every item marked "ask" that this branch finishes needs
# docs/uat/<ID>.md: the few things only the user can judge. Says what is missing and
# fails, so nobody is ever sent an empty or half-written UAT. The format is in the
# loop:ship skill.
set -euo pipefail
base=$(git merge-base origin/main HEAD)
backlog="$(dirname "${BASH_SOURCE[0]:-$0}")/backlog.py"
if [[ ! -x "$backlog" ]]; then backlog="$BIRYANI/scripts/backlog.py"; fi
now=$("$backlog" table) # as this branch leaves it, whether that is one table or a file per item
asked=$("$backlog" table "$base" | awk -F'|' '
  /^## / { open = ($0 == "## Open") }
  open && /^\| B-/ {
    for (i = 1; i <= NF; i++) gsub(/^ +| +$/, "", $i)
    if ($(NF - 2) == "ask") print $2
  }')
problems=
for id in $asked; do
  if ! sed -n '/^## Done$/,$p' <<< "$now" | grep "^| $id |" | grep -q '✅'; then continue; fi
  file="docs/uat/$id.md"
  if [[ ! -s "$file" ]]; then problems+="- $file is missing. $id is marked \"ask\", so it needs a UAT."$'\n'; continue; fi
  problems+=$(tr -d '\r' < "$file" | awk -v file="$file" '
    function bad(text) { print "- " file ": " text }
    function finish() {
      if (!n) return
      if (!does) bad("case " n " has no **Do:** line")
      if (!judge) bad("case " n " has no **Judge:** line that asks a question")
      if (!why) bad("case " n " has no **Only you because:** line")
    }
    /^\*\*Claude checked:\*\* *[^ ]/ { checked = 1 }
    /^## [0-9]+\. +[^ ]/ { finish(); n++; does = judge = why = 0
      if ($2 != n ".") bad("cases must be numbered 1, 2, 3 in order") ; next }
    /^## / { bad("\"" $0 "\" is not a numbered case") }
    /^\*\*Do:\*\* *[^ ]/ { does = 1 }
    /^\*\*Judge:\*\* *[^ ].*\?/ { judge = 1 }
    /^\*\*Only you because:\*\* *[^ ]/ { why = 1 }
    END {
      finish()
      if (!checked) bad("no **Claude checked:** line saying what is already proven")
      if (n < 1) bad("there are no cases")
      if (n > 5) bad("there are " n " cases, and five is the most")
    }')
  if [[ -n "$problems" && "$problems" != *$'\n' ]]; then problems+=$'\n'; fi
done
if [[ -n "$problems" ]]; then printf '%s' "$problems"; exit 1; fi
