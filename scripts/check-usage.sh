#!/usr/bin/env bash
# Stops the run when too much of the Claude plan is used. MAX_USAGE comes from
# policy.json. Without a reading, automatic runs stop too, and no-reading.sh tells the
# owner. Also restarts a review that was cut off, once there is room.
set -e
if [[ "$MODE" == stop ]]; then echo 'mode=stop' >> "$GITHUB_OUTPUT"; exit 0; fi
# Running the checks again takes no Claude, so it doesn't wait for room.
if [[ "$MODE" == recheck ]]; then echo 'mode=recheck' >> "$GITHUB_OUTPUT"; exit 0; fi
"$BIRYANI/scripts/claude-usage.sh" > "$RUNNER_TEMP/usage.env"
source "$RUNNER_TEMP/usage.env"
how='Asked Claude, with one tiny request.'
if [[ "${read_by:-}" == server ]]; then how='Read by the home server, for free.'; fi
echo "Claude usage before this run: ${five_hour:-?}% of the 5-hour limit, ${week:-?}% of the weekly limit ($status). $how" | tee -a "$GITHUB_STEP_SUMMARY"
skip=
# A warning or a refusal says enough without the percentages.
readable=yes
if [[ -z "$five_hour$week" && "$status" != rejected && "$status" != allowed_warning ]]; then readable=no; fi
if [[ "$status" == rejected ]]; then skip='Your Claude usage limit is reached.'; fi
# Runs you start yourself only stop when the limit is actually reached.
if [[ "$BY_HAND" != true ]]; then
  if (( ${five_hour:-0} >= MAX_USAGE || ${week:-0} >= MAX_USAGE )); then skip="Usage is at or over $MAX_USAGE%."; fi
  if [[ "$status" == allowed_warning && -z "$five_hour$week" ]]; then skip='Close to your Claude usage limit.'; fi
  if [[ "$readable" == no ]]; then skip='Could not read your Claude usage.'; fi
  # Telling the owner must never be what breaks a run.
  "$BIRYANI/scripts/no-reading.sh" "$readable" || echo '::warning::Could not update the issue about reading your Claude usage.'
elif [[ "$readable" == no ]]; then
  echo '::warning::Could not read your Claude usage. You started this run yourself, so it goes ahead.'
fi
if [[ -n "$skip" ]]; then
  echo "::notice::$skip Skipping this turn."
  echo "$skip Skipping this turn." >> "$GITHUB_STEP_SUMMARY"
  MODE=stop
fi
if [[ "$MODE" == review ]]; then
  # After a cancel there may be no failed jobs to pick out. Then run all of it again.
  gh api -X POST "repos/$GITHUB_REPOSITORY/actions/runs/$REVIEW_RUN/rerun-failed-jobs" --silent ||
    gh api -X POST "repos/$GITHUB_REPOSITORY/actions/runs/$REVIEW_RUN/rerun" --silent
  echo 'Restarted checks or a review that were cut off.' | tee -a "$GITHUB_STEP_SUMMARY"
  MODE=stop
fi
echo "mode=$MODE" >> "$GITHUB_OUTPUT"
