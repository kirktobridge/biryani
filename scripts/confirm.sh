#!/usr/bin/env bash
# Checks that Claude really did what this run was for, and fails the run if not.
set -e
repo="repos/$GITHUB_REPOSITORY"
case "$MODE" in
  new|resume)
    url=$(gh pr list --repo "$GITHUB_REPOSITORY" --head "$BRANCH" --state all --json url --jq '.[0].url // empty')
    if [[ -n "$url" ]]; then
      echo "Opened $url" >> "$GITHUB_STEP_SUMMARY"
    elif git diff --quiet "$START" HEAD; then
      echo '::error::Claude made no progress in this run.'; exit 1
    else
      echo "::notice::Not finished yet. The work is saved on $BRANCH and the next run carries on."
    fi ;;
  fix)
    # Asks the branch itself. For a few seconds after a push, the pull request can still
    # name the old commit, and a finished fix was once called "changed nothing" that way.
    # If git can't tell, the run fails, because a wrong label stops the whole loop.
    now=$(git -c core.hooksPath=/dev/null -c http.https://github.com/.extraheader= -c credential.helper= \
      -c credential.helper='!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f' \
      ls-remote "https://github.com/$GITHUB_REPOSITORY.git" "refs/heads/$BRANCH")
    if [[ "${now%%[[:space:]]*}" == "$OLD_SHA" ]]; then
      if [[ "$FIX_RESULT" != success ]]; then echo '::error::Claude was cut off before it changed anything.'; exit 1; fi
      gh label create needs-you --repo "$GITHUB_REPOSITORY" --force --color d93f0b --description "Claude is stuck on this"
      gh api "$repo/issues/$PR/labels" -f 'labels[]=needs-you' --silent
      gh api "$repo/issues/$PR/assignees" -f "assignees[]=$GITHUB_REPOSITORY_OWNER" --silent
      echo "::warning::Claude changed nothing on #$PR, so it's yours now."
    fi ;;
  triage)
    # Feedback only counts as sorted when a script saw it happen. Claude's own word isn't
    # enough: it once said so while its push had been refused, and the answers were lost.
    url=$(gh pr list --repo "$GITHUB_REPOSITORY" --head "$BRANCH" --state all --json url --jq '.[0].url // empty')
    # The mark that save-triage.sh leaves, from this run only.
    said=$(gh api --paginate "$repo/issues/$ISSUE/comments?per_page=100" --jq \
      ".[] | select(.user.type == \"Bot\" and ((.body // \"\") | contains(\"<!-- biryani:sorted $GITHUB_RUN_ID -->\"))) | .id" | wc -l)
    left=$(git diff --name-only "$START" -- docs; git ls-files --others --exclude-standard -- docs)
    if [[ -z "$url" && ( "$said" == 0 || -n "$left" ) ]]; then
      echo "::error::The feedback in #$ISSUE was not saved, so it will be sorted again."
      # Claude's output is hidden, so this is the only trace of a refused command.
      jq -r '.. | .permission_denials? // empty | .[] | .tool_input.command // empty | gsub("\\s+"; " ") | "Refused: \(.[:200])"' \
        "$RUNNER_TEMP/claude-execution-output.json" 2> /dev/null || true
      exit 1
    fi
    if [[ "$said" == 0 ]]; then
      gh api "$repo/issues/$ISSUE/comments" -f body="Your feedback is sorted into the backlog in $url." --silent
    fi
    gh label create triaged --repo "$GITHUB_REPOSITORY" --force --color 0e8a16 --description "Feedback is in the backlog"
    gh api "$repo/issues/$ISSUE/labels" -f 'labels[]=triaged' --silent
    gh api -X PATCH "$repo/issues/$ISSUE" -f state=closed --silent # a feedback form is still open
    if [[ -z "$url" ]]; then echo carry_on=yes >> "$GITHUB_OUTPUT"; fi ;;
esac
