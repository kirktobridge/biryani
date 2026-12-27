#!/usr/bin/env bash
# Back to back: starts the project's next run right away. It counts as a timed run,
# so every limit applies. BUILD_WORKFLOW is the project's file that calls build.yml.
set -e
source <("$BIRYANI/scripts/policy.sh")
if [[ "$back_to_back" != true || "$paused" == true ]]; then echo 'Back to back is off. The timer starts the next run.'; exit 0; fi
gh api "repos/$GITHUB_REPOSITORY/actions/workflows/$BUILD_WORKFLOW/dispatches" -f ref=main -F 'inputs[timer]=true' --silent ||
  echo '::warning::Could not start the next run. The timer will.'
