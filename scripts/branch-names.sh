# The one place that says which branch names mean what. Other scripts source this file.
# shellcheck shell=bash
LOOP_KINDS=(run triage saved) # branches the loop makes for itself
CHAT_KINDS=(idea)             # branches a chat may make, through save-idea.sh

# kind_of auto/idea-x -> idea. Nothing for a name that isn't on the lists.
kind_of() {
  local kind
  for kind in "${LOOP_KINDS[@]}" "${CHAT_KINDS[@]}"; do
    if [[ "$1" == "auto/$kind-"?* ]]; then echo "$kind"; return; fi
  done
}
is_chat_kind() { [[ -n "$1" && " ${CHAT_KINDS[*]} " == *" $1 "* ]]; }

# Reads file names, one per line. What a chat may change without the owner merging it.
not_backlog() { grep -vE '^docs/(BACKLOG\.md|backlog/.+|plans/.+)$' || true; }
in_backlog() { grep -E '^docs/(BACKLOG\.md|backlog/.+|plans/.+)$' || true; }
