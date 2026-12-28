#!/usr/bin/env bash
# The one playtest issue and its three states. Each is a hidden mark in its text:
#   ready     <!-- biryani:ready -->     waits for you to tick Start. Costs nothing.
#   starting  <!-- biryani:starting -->  you ticked Start; the Q&A comes next.
#   started   <!-- biryani:started <time> <fingerprint> -->  the Q&A is there, and
#             nothing gets built until you close the issue.
# Source this file for the functions below. It needs $repo.

ready_text() {
  cat <<END
@$GITHUB_REPOSITORY_OWNER, there is something new to play with. Got about 15 minutes? Tick the box.

- [ ] **Start the playtest**

Claude then looks at the app as it is right then and puts a short Q&A here. Until you close this issue, nothing new gets built, so the app holds still while you test. Open "Try it" issues are gathered up here too.

There is no rush: waiting costs nothing, and this never goes out of date. To skip this round, close the issue without starting.

<!-- biryani:ready -->
END
}

# Did you tick Start? Takes the issue's text.
is_pressed() {
  grep -q '<!-- biryani:starting -->' <<< "$1" ||
    { grep -q '<!-- biryani:ready -->' <<< "$1" && grep -qi '^- \[x\] \*\*Start the playtest\*\*' <<< "$1"; }
}

# Changes when you tick or untick anything. Ignores spaces, which GitHub may change.
fingerprint() { grep -v '<!-- biryani:started ' | tr -d '[:space:]' | cksum | cut -d' ' -f1; }

make_ready() { # issue number
  ready_text > "$RUNNER_TEMP/ready.md"
  gh api -X PATCH "$repo/issues/$1" -f title='Ready to playtest' -F body=@"$RUNNER_TEMP/ready.md" --silent
}
