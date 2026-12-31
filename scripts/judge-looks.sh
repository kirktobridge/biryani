#!/usr/bin/env bash
# Adds how it looks to the review. Claude only said which of the project's criteria are broken
# and where. What that leads to is decided here, so nothing gets waved through as "minor".
# RESULT is the review, LOOKS what the look at the pictures found, SEND_BACK how many criteria
# send a change back (they come first), ROUNDS how often this one was sent back for its looks.
# Run it in the checkout that was reviewed. Prints the whole review.
set -euo pipefail
found='[]'
if [[ -s screenshots/changed/found.json ]]; then found=$(< screenshots/changed/found.json); fi
# Views of screens that main doesn't have. Whatever is wrong there, this change made.
made='[]'
if [[ -s screenshots/changed/new.json ]]; then made=$(< screenshots/changed/new.json); fi
jq -nc --argjson review "$RESULT" --argjson looks "${LOOKS:-null}" --argjson found "$found" --argjson made "$made" \
  --argjson send_back "${SEND_BACK:-0}" --argjson rounds "${ROUNDS:-0}" '
  def plain: tostring | gsub("\\s+"; " ") | gsub("[<>@`]"; "");
  def views: map(.view) | unique | if length > 3 then "\(.[:3] | join(", ")) and \(length - 3) more" else join(", ") end;
  # The change did it: the flaw was not there before, or the part that has it was not. A new panel is
  # not fine because the one next to it always looked that way.
  def new($view): .before == "no" or .part_before == "no" or (([.before, .part_before] | index("yes")) == null and ($made | index($view)) != null);
  [($looks.pictures // [])[] | (.name | split("/") | last | rtrimstr(".png") | plain) as $view | .broken[] | select(new($view)) | . + {view: $view}] as $new
  | ([$new[] | select(.criterion >= 1 and .criterion <= $send_back and .still_a_flaw != "no")] | group_by(.criterion)
      | map("\(.[0].what | plain) Where: \(.[0].where | plain) (\(views)). Good would be: \(.[0].good | plain)")) as $off
  | ($found | group_by(.what) | map("\(.[0].what | plain) (\(views)). A script measured this.")) as $broken
  | ($off + $broken) as $problems
  | (([$new[] | select(.criterion > $send_back and .still_a_flaw != "no")] | group_by(.criterion) | map("\(.[0].what | plain) (\(views))"))
    # What the plan wants is not a flaw. It is still noted, so that nothing disappears without a word.
    + ([$new[] | select(.criterion >= 1 and .still_a_flaw == "no")] | group_by(.criterion) | map("Meant that way, says the plan: \(.[0].what | plain) (\(views))"))) as $notes
  | $review | del(.pictures) | .notes = $notes
  | if ($problems | length) == 0 then .
    elif $rounds >= 2 then .follow_ups = ((.follow_ups // []) + $problems[:3])
    else .verdict = "changes" | .looks = true
      | .summary += "\n\n**Looks off, so this goes back:**\n" + ($problems | map("- " + .) | join("\n"))
        + "\n\nTake these pictures again after the fix. If the item asks for exactly this, leave it and say so in a `Looks:` line: after two rounds it is merged, and the user decides."
    end'
