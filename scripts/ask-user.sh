#!/usr/bin/env bash
# After a merge: opens a UAT issue for each item marked "ask", and asks what only you
# can answer.
# Nothing else waits for the answers.
set -e
source "$BIRYANI/scripts/talk-link.sh"
repo="repos/$GITHUB_REPOSITORY"
before=$(gh api "$repo/commits/$MERGED" --jq '.parents[0].sha')
gh api "$repo/contents/docs/BACKLOG.md?ref=$before" -H 'Accept: application/vnd.github.raw+json' > before.md
gh api "$repo/contents/docs/BACKLOG.md?ref=$MERGED" -H 'Accept: application/vnd.github.raw+json' > after.md
# "ID <tab> title" for each open row marked "ask".
awk -F'|' '
  /^## / { open = ($0 == "## Open") }
  open && /^\| B-/ {
    for (i = 1; i <= NF; i++) gsub(/^ +| +$/, "", $i)
    if ($(NF - 2) == "ask") print $2 "\t" $3
  }' before.md > asked.tsv
# The chat links need the issue's number, so they go in once it exists.
add_links() {
  gh api -X PATCH "$repo/issues/$1" -F body=@"$2" --silent || echo "::warning::#$1 has no links to talk it through."
}
while IFS=$'\t' read -r id title; do
  if ! sed -n '/^## Done$/,$p' after.md | grep "^| $id |" | grep -q '✅'; then continue; fi
  # check-uat.sh made sure of this file before the merge.
  if ! gh api "$repo/contents/docs/uat/$id.md?ref=$MERGED" -H 'Accept: application/vnd.github.raw+json' > uat.md; then
    echo "::warning::$id has no docs/uat/$id.md, so there is no UAT for it."; continue
  fi
  write_uat() { ID="$id" TITLE="$title" OWNER="$GITHUB_REPOSITORY_OWNER" ISSUE="$1" "$BIRYANI/scripts/uat-issue.sh" < uat.md > ask.md; }
  write_uat ''
  gh label create playtest --repo "$GITHUB_REPOSITORY" --force --color 1d76db --description "Your feedback on the app"
  gh label create one-item --repo "$GITHUB_REPOSITORY" --force --color c5def5 --description "Feedback on one shipped item"
  number=$(gh api "$repo/issues" -f title="UAT: $title" -F body=@ask.md -f 'labels[]=playtest' -f 'labels[]=one-item' \
    -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --jq .number)
  write_uat "$number"; add_links "$number" ask.md
  # Locked issues still take comments from you, but not from strangers.
  gh api -X PUT "$repo/issues/$number/lock" --silent
done < asked.tsv

# Questions that this change put under "Needs you".
questions() {
  awk -F'|' '
    /^## / { open = ($0 == "## Open") }
    open && /^\| B-/ {
      for (i = 1; i <= NF; i++) gsub(/^ +| +$/, "", $i)
      if ($(NF - 1) ~ /\?/) print $2 "\t" $3 "\t" $(NF - 1)
    }' "$1"
}
questions before.md > before.tsv
questions after.md | { grep -vxFf before.tsv || true; } > new.tsv
write_questions() {
  {
    echo "@$GITHUB_REPOSITORY_OWNER, these need your answer before they can be built. Tick an option, or comment. Other work carries on meanwhile."
    # A question can end with "Options: one; two (recommended); three".
    while IFS=$'\t' read -r id title question; do
      printf '\n**%s: %s**\n\n%s\n\n' "$id" "$title" "${question%%Options:*}"
      if [[ "$question" == *Options:* ]]; then
        tr ';' '\n' <<< "${question#*Options:}" | sed -E 's/^ +| +$//g; /^$/d; s/^/- [ ] /'
      fi
      if [[ -n "$1" ]]; then printf '\n[Talk this one through](%s)\n' "$(talk_link "$1" "$id in ")"; fi
    done < new.tsv
    if [[ -n "$1" ]]; then printf '\nMore than one that needs some back and forth? [Talk it all through with Claude](%s). The chat saves what you agree on, and closes this issue.\n' "$(talk_link "$1")"; fi
    printf '\n**Close this issue when you are done.** %s\n' "$NOTE"
  } > questions.md
}
if [[ -s new.tsv ]]; then
  write_questions ''
  gh label create playtest --repo "$GITHUB_REPOSITORY" --force --color 1d76db --description "Your feedback on the app"
  gh label create one-item --repo "$GITHUB_REPOSITORY" --force --color c5def5 --description "Feedback on one shipped item"
  gh label create question --repo "$GITHUB_REPOSITORY" --force --color d876e3 --description "Needs your answer before it is built"
  number=$(gh api "$repo/issues" -f title='Questions before I build' -F body=@questions.md -f 'labels[]=playtest' \
    -f 'labels[]=one-item' -f 'labels[]=question' -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --jq .number)
  write_questions "$number"; add_links "$number" questions.md
  gh api -X PUT "$repo/issues/$number/lock" --silent
fi
