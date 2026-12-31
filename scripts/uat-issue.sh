#!/usr/bin/env bash
# Turns docs/uat/<ID>.md (on standard input) into the text of a UAT issue. Used by
# ask-user.sh. Usage: ID=B-17 TITLE=<title> PR=<number> OWNER=<login> SITE=<url> NOTE=<reminder> uat-issue.sh
# With ISSUE=<its own number> it also has the links that open a chat about it.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/talk-link.sh"
uat=$(tr -d '\r')
cases=$(grep -cE '^## [0-9]+\. ' <<< "$uat" || true)
echo "@$OWNER, **$TITLE** is live ($ID, #$PR). There $([[ $cases == 1 ]] && echo 'is 1 thing' || echo "are $cases things") only you can judge, at about a minute each."
if [[ -n "$SITE" ]]; then printf '\nUse [the live site](%s). Give it a few minutes, and refresh once if it looks unchanged.\n' "$SITE"; fi
case_link=
if [[ -n "${ISSUE:-}" ]]; then case_link=$(talk_link "$ISSUE" 'case CASENUMBER of '); fi
awk -v link="$case_link" '
  function boxes(  to) {
    if (!n) return
    print "\n- [ ] Good\n- [ ] Not right"
    if (link != "") { to = link; sub(/CASENUMBER/, number, to); print "\n[Talk this one through](" to ")" }
  }
  /^\*\*Claude checked:\*\*/ { print "\n" $0; next }
  /^## [0-9]+\. / { boxes(); n++; number = $2 + 0; print "\n#" $0 "\n"; next }
  /^\*\*Only you because:\*\*/ { next }
  n && NF { print (/^\*\*Judge:/ ? "\n" : "") $0 }
  END { boxes() }' <<< "$uat"
cat <<END

### Anything else?

$(if [[ -n "${ISSUE:-}" ]]; then echo "[Talk it through with Claude]($(talk_link "$ISSUE")) if it needs some back and forth. Tick the boxes first: the chat reads them, saves what you agree on, and closes this issue. Or comment with whatever you noticed."; else echo "Comment with whatever you noticed."; fi) For a "Not right", say what is off if you can, but the tick alone is enough. $NOTE

**Close this issue when you are done**, or to skip it. Nothing waits for it, and if everything is good there is no need to write anything.
END
