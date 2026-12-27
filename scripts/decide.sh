#!/usr/bin/env bash
# Decides what this run should do. No Claude here, so finding nothing costs nothing.
# Writes mode=stop|fix|review|resume|triage|new|ask (and what goes with it) to
# GITHUB_OUTPUT, and what it collected (feedback.md, notes.md, ...) to RUNNER_TEMP.
set -e
repo="repos/$GITHUB_REPOSITORY"
owner="$GITHUB_REPOSITORY_OWNER"
out() { echo "$1" >> "$GITHUB_OUTPUT"; }
stop() { echo "::notice::$1"; echo "$1" >> "$GITHUB_STEP_SUMMARY"; out mode=stop; exit 0; }
if [[ -n "$ITEM" && ! "$ITEM" =~ ^B-[0-9]{2,}$ ]]; then
  echo "::error::'$ITEM' is not a backlog ID like B-17"; exit 1
fi
if [[ ! "$MINUTES" =~ ^[0-9]{1,2}$ ]] || (( 10#$MINUTES < 1 || 10#$MINUTES > 50 )); then
  echo '::error::Minutes must be a number from 1 to 50'; exit 1
fi

# Runs you start yourself skip the limits that hold the others back.
if [[ "$BY_HAND" != true ]]; then
  if [[ "$PAUSED" == true ]]; then stop "This project is paused in Biryani's policy.json."; fi
  # Two failed runs in a row stop everything else.
  stuck=$(gh api "$repo/issues?labels=run-failed,needs-you&state=open" --jq '.[0].number // empty')
  if [[ -n "$stuck" ]]; then stop "Runs keep failing, so Claude has stopped. See issue #$stuck, and close it to carry on."; fi
fi

# 1. Is one of Claude's pull requests open?
pr=$(gh api --paginate "$repo/pulls?state=open&per_page=100" --jq \
  '.[] | select((.head.ref | startswith("auto/")) and .head.repo.full_name == .base.repo.full_name) | .number' | head -1)
if [[ -n "$pr" ]]; then
  info=$(gh api "$repo/pulls/$pr")
  branch=$(jq -r .head.ref <<< "$info")
  sha=$(jq -r .head.sha <<< "$info")
  state=$(jq -r .mergeable_state <<< "$info")
  if jq -e 'any(.labels[]; .name == "needs-you")' <<< "$info" > /dev/null; then
    stop "Pull request #$pr needs you. Remove its needs-you label to have Claude try again."
  fi
  checks=$(gh api "$repo/commits/$sha/check-runs?per_page=100")
  failed=$(jq '[.check_runs[] | select((.name | test("(^|/ )(checks|verdict)$")) and .conclusion == "failure")] | length' <<< "$checks")
  # Fixes that were cut short, saved by "Save unfinished work" below.
  saves=$(gh api --paginate "$repo/pulls/$pr/commits?per_page=100" --jq '.[] | select(.commit.message | startswith("wip: unfinished fix")) | .sha')
  unfinished=no
  if grep -q "$sha" <<< "$saves"; then unfinished=yes; fi

  # A review that never finished (say, usage ran out) only needs restarting.
  if [[ "$state" != dirty && "$failed" == 0 && "$unfinished" == no ]] &&
    jq -e 'any(.check_runs[]; (.name | test("(^|/ )review$")) and (.conclusion | IN("failure", "timed_out", "cancelled")))' <<< "$checks" > /dev/null; then
    run=$(gh api "$repo/actions/workflows/$REVIEW_WORKFLOW/runs?head_sha=$sha&per_page=1" --jq '.workflow_runs[0] | "\(.id) \(.run_attempt)"')
    if (( ${run#* } < MAX_ROUNDS )); then out mode=review; out "run=${run% *}"; exit 0; fi
    failed=1
  fi

  if [[ "$state" != dirty && "$failed" == 0 && "$unfinished" == no ]]; then
    stop "Pull request #$pr is waiting for its checks or for you to merge it. Nothing to build."
  fi
  # Runs that GitHub held never ran, so they don't count.
  rounds=$(gh api "$repo/actions/workflows/$REVIEW_WORKFLOW/runs?branch=$branch&per_page=100" --jq '[.workflow_runs[] | select(.conclusion != "action_required")] | length')
  rounds=$((rounds + $(grep -c . <<< "$saves" || true)))
  if (( rounds >= MAX_ROUNDS )); then
    gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
    gh api "$repo/issues/$pr/labels" -f 'labels[]=needs-you' --silent
    gh api "$repo/issues/$pr/assignees" -f "assignees[]=$owner" --silent
    stop "Pull request #$pr still has problems after $rounds rounds. It needs you."
  fi
  out mode=fix; out "pr=$pr"; out "branch=$branch"; out "sha=$sha"
  exit 0
fi

# 2. Did an earlier run leave an item half built? Its branch has no pull request.
for branch in $(gh api --paginate "$repo/git/matching-refs/heads/auto/run-" --jq '.[].ref | sub("^refs/heads/"; "")'); do
  if [[ "$(gh api "$repo/pulls?state=all&head=$owner:$branch" --jq length)" != 0 ]]; then continue; fi
  if [[ -n "$ITEM" ]]; then
    stop "There is unfinished work on $branch. Run this again with the item left blank to finish it, or delete that branch to drop it."
  fi
  shifts=$(gh api "$repo/compare/main...$branch" --jq '[.commits[] | select(.commit.message | startswith("wip: end of shift"))] | length')
  if (( shifts >= MAX_SHIFTS )) && [[ "$BY_HAND" != true ]]; then
    gh label create run-failed --repo "$GITHUB_REPOSITORY" --force --color b60205 --description "An automated run failed"
    gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
    gh api "$repo/issues" -f title='An item is taking too long' -f 'labels[]=run-failed' -f 'labels[]=needs-you' -f "assignees[]=$owner" --silent \
      -f body="@$owner, \`$branch\` isn't finished after $shifts runs. The work so far is saved there. To keep going, start a run by hand. To drop it, delete the branch and close this issue."
    stop "$branch isn't finished after $shifts runs. It needs you."
  fi
  out mode=resume; out "branch=$branch"
  exit 0
done

if [[ -n "$ITEM" ]]; then out mode=new; out "branch=auto/run-$GITHUB_RUN_ID"; exit 0; fi

# 3. Is there playtest feedback to sort? Only people with access count:
#    the repo is public, so strangers' comments are ignored.
playtests=$(gh api --paginate "$repo/issues?labels=playtest&state=all&per_page=100" --jq '.[] | select(.pull_request == null)' | jq -s .)
trusted='select(.user.type == "User" and (.author_association | IN("OWNER", "MEMBER", "COLLABORATOR")))'
# Closed playtest issues, and feedback forms whether closed or not.
for issue in $(jq -r ".[] | select(all(.labels[]; .name != \"triaged\")) |
  select(.state == \"closed\" or (any(.labels[]; .name == \"feedback\") and ([$trusted] | length > 0))) | .number" <<< "$playtests"); do
  {
    gh api "$repo/issues/$issue" --jq "$trusted | .body // empty"
    gh api --paginate "$repo/issues/$issue/comments?per_page=100" --jq ".[] | $trusted | .body, \"\""
  } > "$RUNNER_TEMP/feedback.md"
  # What the issue asked, so that "do the second one" makes sense.
  gh api "$repo/issues/$issue" --jq 'select(.user.login == "github-actions[bot]") | .body' > "$RUNNER_TEMP/question.md"
  # Ticked boxes are an answer too, even without a comment.
  if grep -q '[^[:space:]]' "$RUNNER_TEMP/feedback.md" || grep -qi '^- \[x\]' "$RUNNER_TEMP/question.md"; then
    out mode=triage; out "issue=$issue"; out "branch=auto/triage-$issue-$GITHUB_RUN_ID"
    exit 0
  fi
  gh label create triaged --repo "$GITHUB_REPOSITORY" --force --color 0e8a16 --description "Feedback is in the backlog"
  gh api "$repo/issues/$issue/labels" -f 'labels[]=triaged' --silent
done

# 4. Is there an open item that isn't waiting on an answer?
gh api "$repo/contents/docs/BACKLOG.md?ref=main" -H 'Accept: application/vnd.github.raw+json' > "$RUNNER_TEMP/backlog.md"
# Prints "ID <tab> title <tab> question" for each row of the Open table.
awk -F'|' '
  /^## / { open = ($0 == "## Open") }
  open && /^\| B-/ {
    for (i = 1; i <= NF; i++) gsub(/^ +| +$/, "", $i)
    print $2 "\t" $3 "\t" $(NF - 1)
  }' "$RUNNER_TEMP/backlog.md" > "$RUNNER_TEMP/open.tsv"
if ! grep -q '^## Open$' "$RUNNER_TEMP/backlog.md"; then
  echo '::error::docs/BACKLOG.md has no "## Open" section'; exit 1
fi
if awk -F'\t' '$3 == "" { found = 1 } END { exit !found }' "$RUNNER_TEMP/open.tsv"; then
  out mode=new; out "branch=auto/run-$GITHUB_RUN_ID"; exit 0
fi

# 5. Nothing left to build: ask for a playtest, once. Requests to try one
#    item and questions about one (opened by ask-user.sh) don't count.
asked=$(jq -r '.[] | select(.state == "open" and any(.labels[]; .name == "question")) | .body // ""' <<< "$playtests")
playtests=$(jq 'map(select(.user.login == "github-actions[bot]" and all(.labels[]; .name != "one-item")))' <<< "$playtests")
if jq -e 'any(.[]; .state == "open")' <<< "$playtests" > /dev/null; then
  stop "The backlog is empty and a playtest issue is already open. Waiting for your feedback."
fi
last=$(jq -r 'map(.created_at) | max // "2000-01-01T00:00:00Z"' <<< "$playtests")
gh api --paginate "$repo/pulls?state=closed&base=main&per_page=100" --jq \
  ".[] | select(.merged_at != null and .merged_at > \"$last\" and (.head.ref | startswith(\"auto/run-\"))) | \"- \(.title) (#\(.number))\"" \
  > "$RUNNER_TEMP/shipped.md"
if [[ ! -s "$RUNNER_TEMP/shipped.md" && "$(jq length <<< "$playtests")" != 0 ]]; then
  stop "The backlog is empty and nothing has shipped since the last playtest."
fi
grep -oE '\(#[0-9]+\)$' "$RUNNER_TEMP/shipped.md" | tr -dc '0-9\n' | while read -r n; do
  gh api --paginate "$repo/issues/$n/comments?per_page=100" --jq \
    '[.[] | select(.user.login == "github-actions[bot]") | .body | split("<!-- follow-ups -->")[1] // empty] | last // empty'
done | { grep '[^[:space:]]' || true; } > "$RUNNER_TEMP/notes.md"
# Leave out what a question issue is already asking.
while IFS=$'\t' read -r id rest; do
  if ! grep -qw -- "$id" <<< "$asked"; then printf '%s\t%s\n' "$id" "$rest"; fi
done < "$RUNNER_TEMP/open.tsv" > "$RUNNER_TEMP/waiting.tsv"
mv "$RUNNER_TEMP/waiting.tsv" "$RUNNER_TEMP/open.tsv"
out mode=ask
