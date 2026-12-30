#!/usr/bin/env bash
# Finds out how much of the Claude plan is used. USAGE_READING is what the home server
# last read (scripts/timer.py), and costs nothing. If that is missing or old, this sends
# one tiny request and reads the usage report that comes back with it.
# Needs CLAUDE_CODE_OAUTH_TOKEN. Prints shell assignments:
#   read_by=server|claude
#   status=allowed|allowed_warning|rejected|unknown
#   five_hour=<percent or empty>  week=<percent or empty>
set -uo pipefail
if [[ "${USAGE_READING:-}" =~ ^five_hour=([0-9]{1,3})\ week=([0-9]{1,3})\ at=([0-9]{1,12})$ ]]; then
  five_hour=$((10#${BASH_REMATCH[1]})) week=$((10#${BASH_REMATCH[2]}))
  age=$(( $(date +%s) - 10#${BASH_REMATCH[3]} ))
  # The server reads every 5 minutes. A little below zero is a clock that runs ahead.
  if (( age >= -120 && age <= 900 )); then
    status=allowed
    if (( five_hour >= 100 || week >= 100 )); then status=rejected; fi
    printf '%s\n' read_by=server "status=$status" "five_hour=$five_hour" "week=$week"
    exit 0
  fi
fi
echo read_by=claude
dir="${RUNNER_TEMP:-/tmp}/claude-usage"
mkdir -p "$dir/empty"
if [[ ! -x "$dir/node_modules/.bin/claude" ]]; then
  npm install --silent --no-fund --no-audit --prefix "$dir" @anthropic-ai/claude-code >&2 || true
fi
# Run in an empty folder so no project instructions are loaded.
(cd "$dir/empty" && timeout 90 "$dir/node_modules/.bin/claude" -p 'Reply with just: ok' \
  --model haiku --max-turns 1 --tools "" --output-format stream-json --verbose \
  < /dev/null > "$dir/out.jsonl" 2> "$dir/err.txt") || true
report=$(jq -Rc 'fromjson? | select(.type == "rate_limit_event") | .rate_limit_info' "$dir/out.jsonl" 2> /dev/null | tail -1)
jq -r '
  def percent: if type == "number" then (. * 100 | round | tostring) else "" end;
  "status=\(.status // "unknown" | select(test("^[a-z_]+$")))",
  "five_hour=\(.unifiedWindows.five_hour.utilization | percent)",
  "week=\(.unifiedWindows.seven_day.utilization | percent)"
' <<< "${report:-"{}"}"
