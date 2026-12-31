# What a review of a finished item should have caught, one per line: B-12 | looks | the button
# is huge. Or just the word none. score.sh counts the marks. Other scripts source this file.
# shellcheck shell=bash
MISSED_LINE='^[-*]? *([A-Z]+-[0-9]+) *\| *(looks|works) *\| *([^|]*[^| ]) *$'

# missed_problem FILE: says what is wrong with it, or nothing.
missed_problem() {
  local off
  if [[ ! -s "$1" ]]; then echo "write $1 first: what a review of a finished item should have caught, or just the word none."; return; fi
  off=$(grep -vE "$MISSED_LINE|^[[:space:]]*$|^[Nn]one\.?[[:space:]]*$" "$1" || true)
  if [[ -n "$off" ]]; then printf '%s\n%s' "each line of $1 is like \"B-12 | looks | the button is huge on a phone\", with looks or works in the middle, or the file just says none. Fix:" "$off"; fi
}

# missed_marks FILE: the part of the reply that says it, with the marks. Nothing if there are none.
missed_marks() {
  local marks
  marks=$(tr -d '<>@`' < "$1" | sed -nE "s/$MISSED_LINE/- \\1: \\3 <!-- biryani:missed \\1 \\2 -->/p")
  if [[ -n "$marks" ]]; then printf '\n**The review should have caught this before you did:**\n%s\n' "$marks"; fi
}
