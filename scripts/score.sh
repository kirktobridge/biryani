#!/usr/bin/env bash
# Keeps score of the reviews, per week: how many changes were reviewed, what was sent back, and
# what the owner found after a review had passed it. No Claude and no file to maintain: it counts
# the reviews that post-review.sh posted, and the marks that save-triage.sh and
# finish-talk.sh leave.
# Usage: score.sh [owner/repo], with gh signed in
set -euo pipefail
repo=${1:-$GITHUB_REPOSITORY}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for ((page = 1; page <= 100; page++)); do
  # One line per comment, so that a page can be counted.
  gh api "repos/$repo/issues/comments?sort=created&direction=asc&per_page=100&page=$page" --jq '.[] | {login: .user.login, assoc: .author_association, body, at: .created_at, on: (.issue_url | split("/") | last)} | @json' > "$work/page"
  cat "$work/page" >> "$work/all"
  if (( $(wc -l < "$work/page") < 100 )); then break; fi
done
jq -rs '
  def week: fromdateiso8601 | . - ((gmtime | strftime("%u") | tonumber) - 1) * 86400 | strftime("%Y-%m-%d");
  [.[] | . + {week: (.at | week)}] as $all
  | [$all[] | select(.login | IN("github-actions[bot]", "claude[bot]"))] as $ours
  # What Claude runs itself, such as save-triage.sh, posts under its own name.
  # A review that a script answered, or a merge that did not work out, says nothing about a reviewer.
  | [$ours[] | select(.login == "github-actions[bot]" and (.body | startswith("### Review: ")) and (.body | contains("<!-- biryani:send-back") or contains("\nThe rest was not reviewed yet, because") | not))
      | {week, on, back: (.body | startswith("### Review: changes needed")),
         looks: (.body | contains("\n<!-- biryani:looks -->"))}] as $reviews
  | [($ours[] | select(.body | contains("<!-- biryani:sorted "))),
      # A chat posts under the name of the owner.
      ($all[] | select((.assoc | IN("OWNER", "MEMBER", "COLLABORATOR")) and (.body | contains("<!-- biryani:talked ")))) | {week, on} + (.body | scan("(?m)^- (.*) <!-- biryani:missed (\\S+) (looks|works) -->$") | {what: .[0], item: .[1], kind: .[2]})] as $missed
  | if ($reviews + $missed | length) == 0 then "No reviews to count yet." else
    "| Week from | Changes reviewed | Sent back for looks | Sent back for something else | You found: looks | You found: something else |",
    "|---|---|---|---|---|---|",
    ([$reviews[], $missed[] | .week] | unique | .[-12:][] as $w
      | ($reviews | map(select(.week == $w))) as $r | ($missed | map(select(.week == $w))) as $m
      | "| \($w) | \($r | map(.on) | unique | length) | \($r | map(select(.looks)) | length) | \($r | map(select(.back and (.looks | not))) | length) | \($m | map(select(.kind == "looks")) | length) | \($m | map(select(.kind == "works")) | length) |"),
    (if ($missed | length) > 0 then "", "What a review had let through, newest first:", "", ($missed | reverse | .[:10][] | "- \(.what) (\(.kind), from #\(.on))") else empty end)
  end' "$work/all"
