#!/usr/bin/env bash
# Turns docs/uat/<ID>.md (on standard input) into the text of a UAT issue. Used by
# ask-user.sh. Usage: ID=B-17 TITLE=<title> PR=<number> OWNER=<login> SITE=<url> NOTE=<reminder> uat-issue.sh
set -euo pipefail
uat=$(tr -d '\r')
cases=$(grep -cE '^## [0-9]+\. ' <<< "$uat" || true)
echo "@$OWNER, **$TITLE** is live ($ID, #$PR). There $([[ $cases == 1 ]] && echo 'is 1 thing' || echo "are $cases things") only you can judge, at about a minute each."
if [[ -n "$SITE" ]]; then printf '\nUse [the live site](%s). Give it a few minutes, and refresh once if it looks unchanged.\n' "$SITE"; fi
awk '
  function boxes() { if (n) print "\n- [ ] Good\n- [ ] Not right" }
  /^\*\*Claude checked:\*\*/ { print "\n" $0; next }
  /^## [0-9]+\. / { boxes(); n++; print "\n#" $0 "\n"; next }
  /^\*\*Only you because:\*\*/ { next }
  n && NF { print (/^\*\*Judge:/ ? "\n" : "") $0 }
  END { boxes() }' <<< "$uat"
cat <<END

### Anything else?

Comment with whatever you noticed. For a "Not right", say what is off if you can, but the tick alone is enough. $NOTE

**Close this issue when you are done**, or to skip it. Nothing waits for it, and if everything is good there is no need to write anything.
END
