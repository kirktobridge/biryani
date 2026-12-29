#!/usr/bin/env bash
# Stops the run when too much of the Claude plan is used. MAX_USAGE comes from
# policy.json. Also restarts a review that was cut off, once there is room.
set -e
if [[ "$MODE" == stop ]]; then echo 'mode=stop' >> "$GITHUB_OUTPUT"; exit 0; fi
# Running the checks again takes no Claude, so it doesn't wait for room.
if [[ "$MODE" == recheck ]]; then echo 'mode=recheck' >> "$GITHUB_OUTPUT"; exit 0; fi
"$BIRYANI/scripts/claude-usage.sh" > "$RUNNER_TEMP/usage.env"
source "$RUNNER_TEMP/usage.env"
echo "Claude usage before this run: ${five_hour:-?}% of the 5-hour limit, ${week:-?}% of the weekly limit ($status)." | tee -a "$GITHUB_STEP_SUMMARY"
skip=
if [[ "$status" == rejected ]]; then skip='Your Claude usage limit is reached.'; fi
# Runs you start yourself only stop when the limit is actually reached.
if [[ "$BY_HAND" != true ]]; then
  if (( ${five_hour:-0} >= MAX_USAGE || ${week:-0} >= MAX_USAGE )); then skip="Usage is at or over $MAX_USAGE%."; fi
  if [[ "$status" == allowed_warning && -z "$five_hour$week" ]]; then skip='Close to your Claude usage limit.'; fi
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
