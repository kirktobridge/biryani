#!/usr/bin/env bash
# Decides what this run should do. No Claude here, so finding nothing costs nothing.
# Writes mode=stop|fix|review|recheck|resume|triage|new|ask (and what goes with it) to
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
source "$BIRYANI/scripts/playtest-state.sh"

# Only people with access count: the repo is public, so strangers are ignored.
trusted='select(.user.type == "User" and (.author_association | IN("OWNER", "MEMBER", "COLLABORATOR")))'

# Reads an issue the loop wrote, and gives the ticked boxes in it, except "Good" and those under
# the parts in $1. A chat settled these: see finish-talk.sh.
open_ticks() {
  awk -v done=",$1," '
    /^### / { part = ""; if ($2 ~ /^[0-9]+\.$/) part = $2 + 0 }
    /^\*\*[A-Z]+-[0-9]+: / { part = substr($1, 3); sub(/:.*/, "", part) }
    index(done, ",all,") || (part != "" && index(done, "," part ",")) { next }
    tolower($0) ~ /^- \[x\]/ && tolower($0) !~ /^- \[x\] good *$/'
}

# Is there feedback to sort? Then that is this run's job.
sort_feedback() {
  # Closed playtest issues, and feedback forms whether closed or not.
  local issue talked
  for issue in $(jq -r ".[] | select(all(.labels[]; .name != \"triaged\")) |
    select(.state == \"closed\" or (any(.labels[]; .name == \"feedback\") and ([$trusted] | length > 0))) | .number" <<< "$playtests"); do
    gh api "$repo/issues/$issue" --jq "$trusted | .body // empty" > "$RUNNER_TEMP/feedback.md"
    gh api --paginate "$repo/issues/$issue/comments?per_page=100" --jq ".[] | $trusted | {body}" > "$RUNNER_TEMP/comments.json"
    # What a chat has settled already is no reason to start Claude.
    talked=$(jq -r '.body | scan("<!-- biryani:talked ([A-Z0-9,-]+|all) -->")[0]' "$RUNNER_TEMP/comments.json" | paste -sd, -)
    jq -r '.body | select(contains("<!-- biryani:talked ") | not)' "$RUNNER_TEMP/comments.json" | cat "$RUNNER_TEMP/feedback.md" - > "$RUNNER_TEMP/unsettled.md"
    jq -r '.body, ""' "$RUNNER_TEMP/comments.json" >> "$RUNNER_TEMP/feedback.md"
    # What the issue asked, so that "do the second one" makes sense.
    gh api "$repo/issues/$issue" --jq 'select(.user.login == "github-actions[bot]") | .body' |
      tr -d '\r' | { grep -vE '\*\*Start the playtest\*\*|\]\(https://claude\.ai/code\?' || true; } > "$RUNNER_TEMP/question.md"
    # Ticked boxes are an answer too, even without a comment. A UAT where everything
    # is "Good" leaves nothing to sort.
    if grep -q '[^[:space:]]' "$RUNNER_TEMP/unsettled.md" ||
      [[ -n "$(open_ticks "$talked" < "$RUNNER_TEMP/question.md")" ]]; then
      out mode=triage; out "issue=$issue"; out "branch=auto/triage-$issue-$GITHUB_RUN_ID"
      exit 0
    fi
    gh label create triaged --repo "$GITHUB_REPOSITORY" --force --color 0e8a16 --description "Feedback is in the backlog"
    gh api "$repo/issues/$issue/labels" -f 'labels[]=triaged' --silent
  done
}

# Writes open.tsv: "ID <tab> title <tab> question" for each row of the Open table.
read_backlog() {
  gh api "$repo/contents/docs/BACKLOG.md?ref=main" -H 'Accept: application/vnd.github.raw+json' > "$RUNNER_TEMP/backlog.md"
  awk -F'|' '
    /^## / { open = ($0 == "## Open") }
    open && /^\| B-/ {
      for (i = 1; i <= NF; i++) gsub(/^ +| +$/, "", $i)
      print $2 "\t" $3 "\t" $(NF - 1)
    }' "$RUNNER_TEMP/backlog.md" > "$RUNNER_TEMP/open.tsv"
  if ! grep -q '^## Open$' "$RUNNER_TEMP/backlog.md"; then
    echo '::error::docs/BACKLOG.md has no "## Open" section'; exit 1
  fi
}

# Writes shipped.md: what merged since the last playtest you did or skipped.
read_shipped() {
  local last
  last=$(jq -r '
    def since: (.body // "") as $b |
      if $b | test("biryani:started [0-9]+") then $b | capture("biryani:started (?<t>[0-9]+)").t | tonumber | todate
      elif $b | test("biryani:(ready|starting) ") then .closed_at
      else .created_at end;
    map(select(.state == "closed") | since) | max // "2000-01-01T00:00:00Z"' <<< "$rounds_done")
  gh api --paginate "$repo/pulls?state=closed&base=main&per_page=100" --jq \
    ".[] | select(.merged_at != null and .merged_at > \"$last\" and (.head.ref | startswith(\"auto/run-\"))) | \"- \(.title) (#\(.number))\"" \
    > "$RUNNER_TEMP/shipped.md"
}

playtests=$(gh api --paginate "$repo/issues?labels=playtest&state=all&per_page=100" --jq '.[] | select(.pull_request == null)' | jq -s .)
rounds_done=$(jq 'map(select(.user.login == "github-actions[bot]" and all(.labels[]; .name != "one-item")))' <<< "$playtests")
playtest=$(jq -r 'map(select(.state == "open")) | .[0].number // empty' <<< "$rounds_done")
text=$(jq -r 'map(select(.state == "open")) | .[0].body // "" | gsub("\r"; "")' <<< "$rounds_done")
pressed=no
if [[ -n "$playtest" ]] && is_pressed "$text"; then pressed=yes; fi

# 1. Is one of Claude's pull requests open? A draft from a chat is being held back.
pr=$(gh api --paginate "$repo/pulls?state=open&per_page=100" --jq \
  '.[] | select((.head.ref | startswith("auto/")) and .head.repo.full_name == .base.repo.full_name and ((.draft and (.head.ref | startswith("auto/idea-"))) | not)) | .number' | head -1)
stuck_pr=
if [[ -n "$pr" ]]; then
  info=$(gh api "$repo/pulls/$pr")
  branch=$(jq -r .head.ref <<< "$info")
  sha=$(jq -r .head.sha <<< "$info")
  state=$(jq -r .mergeable_state <<< "$info")
  if jq -e 'any(.labels[]; .name == "needs-you")' <<< "$info" > /dev/null; then
    # It can't merge by itself, so it doesn't stand in the way of a playtest.
    if [[ "$pressed" == no ]]; then stop "Pull request #$pr needs you. Remove its needs-you label to have Claude try again."; fi
    stuck_pr=$pr
  fi
fi
if [[ -n "$pr" && -z "$stuck_pr" ]]; then
  checks=$(gh api "$repo/commits/$sha/check-runs?per_page=100")
  failed=$(jq '[.check_runs[] | select((.name | test("(^|/ )(checks|verdict)$")) and .conclusion == "failure")] | length' <<< "$checks")
  started=$(jq 'any(.check_runs[]; .name | test("(^|/ )checks$"))' <<< "$checks")
  # Fixes that were cut short, saved by "Save unfinished work" below. Once its checks
  # were allowed to start, such a fix is judged like any other.
  saves=$(gh api --paginate "$repo/pulls/$pr/commits?per_page=100" --jq \
    '.[] | select(.commit.message | startswith("wip: unfinished fix")) | "\(.sha) \(.commit.committer.date // "9999")"')
  unfinished=no
  if [[ "$started" == false ]] && grep -q "^$sha " <<< "$saves"; then unfinished=yes; fi

  # Checks or a review that never finished (cancelled, too slow, usage ran out) only
  # need restarting.
  if [[ "$state" != dirty && "$failed" == 0 && "$unfinished" == no ]] &&
    jq -e 'any(.check_runs[]; ((.name | test("(^|/ )review$")) and .conclusion == "failure") or
      ((.name | test("(^|/ )(checks|review|verdict)$")) and (.conclusion | IN("timed_out", "cancelled"))))' <<< "$checks" > /dev/null; then
    run=$(gh api "$repo/actions/workflows/$REVIEW_WORKFLOW/runs?head_sha=$sha&per_page=1" --jq '.workflow_runs[0] | "\(.id) \(.run_attempt) \(.status) \(.conclusion)"')
    read -r run attempt run_status result <<< "$run"
    # A newer run of the same version may be busy, or have passed.
    if [[ "$run_status" == completed && "$result" != success ]]; then
      if (( attempt < MAX_ROUNDS )); then out mode=review; out "run=$run"; exit 0; fi
      failed=1
    fi
  fi

  # It passed, but main had moved. merge.sh or recheck.sh said what that means.
  if [[ "$state" != dirty && "$failed" == 0 && "$unfinished" == no ]]; then
    mark=$(gh api --paginate "$repo/issues/$pr/comments?per_page=100" --jq \
      ".[] | select(.user.login == \"github-actions[bot]\") | .body // \"\" | scan(\"<!-- biryani:(recheck|send-back) $sha -->\")[]" | tail -1)
    if [[ "$mark" == recheck ]]; then out mode=recheck; out "pr=$pr"; out "branch=$branch"; out "sha=$sha"; exit 0; fi
    if [[ "$mark" == send-back ]]; then failed=1; fi
  fi

  if [[ "$state" != dirty && "$failed" == 0 && "$unfinished" == no ]]; then
    # Checks start within seconds. If they didn't, waiting longer won't help.
    if [[ "$started" == false ]] && jq -e 'now - ((.updated_at // empty) | fromdate) > 3600' <<< "$info" > /dev/null; then
      "$BIRYANI/scripts/needs-you.sh" "$pr" 'Its checks never started. If this page has an "Approve and run" button, press it. Otherwise close and reopen the pull request.'
      stop "The checks on pull request #$pr never started. It needs you."
    fi
    stop "Pull request #$pr is waiting for its checks or for you to merge it. Nothing to build."
  fi
  # Removing the label gives it a fresh start, so only count what came after.
  since=$(gh api --paginate "$repo/issues/$pr/events?per_page=100" --jq '.[] | select(.event == "unlabeled" and .label.name == "needs-you") | .created_at' | tail -1)
  saves=$(awk -v since="$since" 'NF && $2 > since { print $1 }' <<< "$saves")
  # Runs that GitHub held never ran, so they don't count. Saved fixes count once, even
  # if their checks ran later.
  rounds=$(gh api "$repo/actions/workflows/$REVIEW_WORKFLOW/runs?branch=$branch&per_page=100" --jq \
    ".workflow_runs[] | select(.conclusion != \"action_required\" and (.created_at // \"9999\") > \"$since\") | .head_sha // \"-\"" |
    { grep -vxFf <(printf '%s' "$saves") || true; } | wc -l)
  rounds=$((rounds + $(grep -c . <<< "$saves" || true)))
  if (( rounds >= MAX_ROUNDS )); then
    "$BIRYANI/scripts/needs-you.sh" "$pr" "It still has problems after $rounds rounds of fixing."
    stop "Pull request #$pr still has problems after $rounds rounds. It needs you."
  fi
  out mode=fix; out "pr=$pr"; out "branch=$branch"; out "sha=$sha"
  exit 0
fi

# 2. Playtests. While one is under way, the app holds still. There is one issue for
#    them, separate from requests to try one item and questions about one.
if [[ -n "$playtest" && -z "$ITEM" ]]; then
  comments=$(gh api --paginate "$repo/issues/$playtest/comments?per_page=100" --jq ".[] | $trusted | .id" | wc -l)
  if [[ "$text" =~ biryani:started\ ([0-9]+)\ ([0-9]+) ]]; then
    began=${BASH_REMATCH[1]} mark=${BASH_REMATCH[2]}
    if (( $(date +%s) - began < 86400 )); then
      stop "A playtest is under way in #$playtest, so nothing gets built. Close it when you are done."
    fi
    # A day later, building goes on. An untouched list would only go out of date.
    if (( comments == 0 )) && [[ "$(fingerprint <<< "$text")" == "$mark" ]]; then make_ready "$playtest"; fi
  elif [[ "$pressed" == yes ]]; then
    # What you already said gets sorted first, so the Q&A can take it into account.
    if [[ -z "$stuck_pr" ]]; then sort_feedback; fi
    read_backlog
    read_shipped
    grep -oE '\(#[0-9]+\)$' "$RUNNER_TEMP/shipped.md" | tr -dc '0-9\n' | while read -r n; do
      gh api --paginate "$repo/issues/$n/comments?per_page=100" --jq \
        '[.[] | select(.user.login == "github-actions[bot]") | .body | split("<!-- follow-ups -->")[1] // empty] | last // empty'
    done | { grep '[^[:space:]]' || true; } > "$RUNNER_TEMP/notes.md"
    # Leave out what a question issue is already asking.
    asked=$(jq -r '.[] | select(.state == "open" and any(.labels[]; .name == "question")) | .body // ""' <<< "$playtests")
    while IFS=$'\t' read -r id rest; do
      # "After B-5" is an item that waits for another one, not for you.
      if grep -qE '^After B-[0-9, B-]+$' <<< "${rest##*$'\t'}"; then continue; fi
      if ! grep -qw -- "$id" <<< "$asked"; then printf '%s\t%s\n' "$id" "$rest"; fi
    done < "$RUNNER_TEMP/open.tsv" > "$RUNNER_TEMP/waiting.tsv"
    mv "$RUNNER_TEMP/waiting.tsv" "$RUNNER_TEMP/open.tsv"
    # UATs that are still open get a link. They stay separate.
    jq -r '.[] | select(.state == "open" and .user.login == "github-actions[bot]" and any(.labels[]; .name == "one-item") and all(.labels[]; .name != "question")) |
      "\(.number)\t\(.title | sub("^(UAT|Try it): "; ""))"' <<< "$playtests" > "$RUNNER_TEMP/uats.tsv"
    out mode=ask; out "issue=$playtest"
    exit 0
  elif [[ "$(fingerprint <<< "$text")" != "$(ready_text | fingerprint)" ]] && (( comments == 0 )); then
    # Written by an older version of Biryani.
    make_ready "$playtest"
  fi
fi

# 3. Did an earlier run leave an item half built? Its branch has no pull request.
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

# 4. Is there feedback to sort?
sort_feedback

# 5. Is there an open item that isn't waiting on an answer?
read_backlog
if awk -F'\t' '$3 == "" { found = 1 } END { exit !found }' "$RUNNER_TEMP/open.tsv"; then
  out mode=new; out "branch=auto/run-$GITHUB_RUN_ID"; exit 0
fi

# 6. Nothing left to build: offer a playtest, once. No Claude until you press Start.
if [[ -n "$playtest" ]]; then stop "Nothing left to build. Playtest issue #$playtest is waiting for you."; fi
read_shipped
if [[ ! -s "$RUNNER_TEMP/shipped.md" && "$(jq length <<< "$rounds_done")" != 0 ]]; then
  stop "The backlog is empty and nothing has shipped since the last playtest."
fi
ready_text > "$RUNNER_TEMP/ready.md"
gh label create playtest --repo "$GITHUB_REPOSITORY" --force --color 1d76db --description "Your feedback on the app"
number=$(gh api "$repo/issues" -f title='Ready to playtest' -F body=@"$RUNNER_TEMP/ready.md" \
  -f 'labels[]=playtest' -f "assignees[]=$owner" --jq .number)
# Locked issues still take comments from you, but not from strangers.
gh api -X PUT "$repo/issues/$number/lock" --silent
stop "Nothing left to build, so issue #$number offers you a playtest."
