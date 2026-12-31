#!/usr/bin/env bash
# Prints what policy.json says for this project, as shell assignments:
#   max_usage=<percent>  back_to_back=true|false  paused=true|false
# It reads the newest policy.json, not the one from this version of Biryani, so a
# change there reaches every project at once. This is where a smarter "brain" can
# plug in later: see docs/where-its-going/BRAIN.md.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
url="${POLICY_URL:-https://raw.githubusercontent.com/${SHARED_REPO:-kirktobridge/biryani}/main/policy.json}"
policy=$(curl -sfL --max-time 15 --retry 2 "$url" || true)
if ! jq -e 'type == "object"' <<< "${policy:-null}" > /dev/null 2>&1; then
  echo "Could not read the newest policy.json, so this uses the copy in this version." >&2
  policy=$(cat "$here/policy.json")
fi
jq -r --arg repo "$GITHUB_REPOSITORY" '
  ({max_usage: 70, back_to_back: true, paused: false}
    + (del(.projects) | with_entries(select(.key | IN("max_usage", "back_to_back", "paused"))))
    + (.projects[$repo] // {})) |
  # A typo must never lift the limit.
  "max_usage=\(if (.max_usage | type) == "number" and .max_usage >= 1 and .max_usage <= 100 then (.max_usage | floor) else 70 end)",
  "back_to_back=\(.back_to_back == true)",
  "paused=\(.paused != false)"' <<< "$policy"
