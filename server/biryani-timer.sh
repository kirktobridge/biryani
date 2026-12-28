#!/usr/bin/env bash
# The only part that lives on the home server. Run it every 5 minutes. It fetches the
# released timer (scripts/timer.py) and runs it, so changes to that arrive by themselves.
# Setting it up: "The timer" in Biryani's README.
#
# Next to this file goes one named `key`, with the GitHub key and nothing else.
# Add --check to see what it would do, without starting anything.
set -euo pipefail
url="${TIMER_URL:-https://raw.githubusercontent.com/kirktobridge/biryani/v1/scripts/timer.py}"
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
umask 077

# Keep the last one that worked, for when GitHub can't be reached.
if curl -sfL --max-time 20 --retry 2 "$url" -o timer.py.new &&
  python3 -c 'import sys; s = open(sys.argv[1]).read(); compile(s, "timer.py", "exec"); sys.exit(not s.strip())' timer.py.new; then
  mv timer.py.new timer.py
else
  rm -f timer.py.new
  if [[ ! -f timer.py ]]; then echo "Could not fetch $url" | tee -a timer.log; exit 1; fi
  echo 'Could not fetch the newest timer, so this uses the last one.' | tee -a timer.log
fi

GH_TOKEN=$(tr -d '[:space:]' < key)
export GH_TOKEN
python3 timer.py "$here" "$@" 2>&1 | tee -a timer.log
