#!/usr/bin/env bash
# Looks for backlog changes that a chat saved but the loop will never see: a branch
# without a pull request, or a pull request under the wrong name. Tells the owner, and
# merges nothing, because the change may not have been OK'd. No Claude.
set -euo pipefail
if [[ "$PAUSED" == true && "$BY_HAND" != true ]]; then echo 'Paused, so nothing is looked for.'; exit 0; fi
source "$BIRYANI/scripts/branch-names.sh"
repo="repos/$GITHUB_REPOSITORY"
pulls=$(gh api --paginate "$repo/pulls?state=all&per_page=100" --jq '.[] | {number, state, draft, ref: .head.ref, sha: .head.sha, here: (.head.repo.full_name == .base.repo.full_name)}' | jq -s .)

# A draft that was marked as ready doesn't start any checks, so look here too.
for PR in $(jq -r '.[] | select(.state == "open" and .here and .draft != true) | "\(.number) \(.ref)"' <<< "$pulls" |
  while read -r number ref; do if [[ -z "$(kind_of "$ref")" ]]; then echo "$number"; fi; done); do
  PR=$PR "$BIRYANI/scripts/check-name.sh" || true
done

now=$(date +%s)
: > "$RUNNER_TEMP/strays.txt"
gh api --paginate "$repo/branches?per_page=100" --jq '.[] | "\(.commit.sha) \(.name)"' > "$RUNNER_TEMP/branches.txt"
while read -r sha branch; do
  kind=$(kind_of "$branch")
  if [[ "$branch" == main ]] || { [[ -n "$kind" ]] && ! is_chat_kind "$kind"; }; then continue; fi
  # Covered by a pull request, open or closed, unless something was added since.
  if jq -e --arg ref "$branch" --arg sha "$sha" 'any(.[]; .here and .ref == $ref and (.state == "open" or .sha == $sha))' <<< "$pulls" > /dev/null; then continue; fi
  # Fails for a branch that has no history in common with main.
  if ! info=$(gh api "$repo/compare/main...$sha" 2> /dev/null); then continue; fi
  files=$(jq -r '.files[]? | .filename, (.previous_filename // empty)' <<< "$info")
  if [[ -z "$files" || -n "$(not_backlog <<< "$files")" ]]; then continue; fi
  # The chat may still be busy with it.
  saved=$(jq -r '.commits[-1].commit.committer.date | fromdate' <<< "$info")
  if (( now - saved < 3600 )); then continue; fi
  echo "$branch $sha" >> "$RUNNER_TEMP/strays.txt"
done < "$RUNNER_TEMP/branches.txt"

issues=$(gh api --paginate "$repo/issues?labels=biryani-stray&state=all&per_page=100" --jq '.[] | select(.user.login == "github-actions[bot]") | {number, state, body}' | jq -s .)
# Sorted out: every branch the issue names is gone, or has a pull request now.
for issue in $(jq -r '.[] | select(.state == "open") | .number' <<< "$issues"); do
  left=no
  while read -r stray; do
    if grep -qxF "$stray" "$RUNNER_TEMP/strays.txt"; then left=yes; fi
  done < <(jq -r --argjson n "$issue" '.[] | select(.number == $n) | .body // "" | scan("<!-- biryani:stray (.+?) -->")[]' <<< "$issues")
  if [[ "$left" == no ]]; then gh api -X PATCH "$repo/issues/$issue" -f state=closed --silent; fi
done
# Say each one once, even if you closed the issue: that means you know.
while read -r stray; do
  if ! jq -e --arg mark "<!-- biryani:stray $stray -->" 'any(.[]; (.body // "") | contains($mark))' <<< "$issues" > /dev/null; then echo "$stray"; fi
done < "$RUNNER_TEMP/strays.txt" > "$RUNNER_TEMP/new-strays.txt"
if [[ ! -s "$RUNNER_TEMP/new-strays.txt" ]]; then exit 0; fi
{
  echo "@$GITHUB_REPOSITORY_OWNER, a chat saved backlog changes here but never opened a pull request, so the loop won't see them:"
  echo
  while read -r branch sha; do
    echo "- [\`$branch\`](https://github.com/$GITHUB_REPOSITORY/compare/main...$sha) <!-- biryani:stray $branch $sha -->"
  done < "$RUNNER_TEMP/new-strays.txt"
  printf '\n**Want it?** Open the link and press "Create pull request", then merge it yourself. Or tell the chat that made it to save it with Biryani'"'"'s save-idea.sh.\n'
  printf '\n**Not wanted?** Delete the branch, or close this issue. You will not hear about it again.\n'
} > "$RUNNER_TEMP/strays.md"
gh label create biryani-stray --repo "$GITHUB_REPOSITORY" --force --color fbca04 --description "A backlog change the loop can't see"
number=$(gh api "$repo/issues" -f title='A backlog change never reached the loop' -F body=@"$RUNNER_TEMP/strays.md" \
  -f 'labels[]=biryani-stray' -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --jq .number)
# Locked issues still take comments from you, but not from strangers.
gh api -X PUT "$repo/issues/$number/lock" --silent
