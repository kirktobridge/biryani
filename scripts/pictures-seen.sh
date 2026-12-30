#!/usr/bin/env bash
# One line for the review: how many of the pictures the reviewer really opened. It comes from
# the record of what Claude did, not from what Claude says. No record or no pictures, no line.
# When nothing looks different, nobody opened any, and it says if that is odd.
# Run it in the checkout that was reviewed. RECORD is the file with it.
set -euo pipefail
if [[ -f screenshots/changed/list.md ]] && ! compgen -G 'screenshots/changed/*.png' > /dev/null; then
  code=$(sed -nE 's/^\*\*Screen code changed, but no picture did:\*\* //p' screenshots/changed/list.md | tr -d '<>@')
  echo "Pictures: no view looks different from \`main\`.${code:+ Screen code did change: $code}"
  exit 0
fi
if [[ ! -s "${RECORD:-}" || ! -d screenshots ]]; then exit 0; fi
folder=screenshots
if [[ -f screenshots/changed/list.md ]]; then folder=screenshots/changed; fi
opened=$(jq -r '.[] | select(.type == "assistant") | .message.content[]? | select(.type == "tool_use" and .name == "Read") | .input.file_path // empty' "$RECORD")
all=0 seen=0 missed=()
for picture in "$folder"/*.png; do
  [[ -e "$picture" ]] || continue
  all=$((all + 1))
  # A new view is the same picture in both folders.
  name=${picture##*/}
  if grep -qE "(^|/)screenshots/(changed/)?${name//./\\.}\$" <<< "$opened"; then seen=$((seen + 1)); else missed+=("${name%.png}"); fi
done
if [[ $folder == screenshots ]]; then
  if (( all )); then echo "Pictures: the reviewer opened $seen of $all. They were not compared with \`main\`."; fi
else
  left=$(sed -n '/^## Left out/,/^## [^L]/p' screenshots/changed/list.md | grep -c '^- ' || true)
  line="Pictures: the reviewer opened $seen of the $all that show what changed."
  if (( ${#missed[@]} )); then line+=" Not opened: $(printf '%s, ' "${missed[@]}" | tr -cd 'A-Za-z0-9_, -' | sed 's/, $//')."; fi
  if (( left )); then line+=" $left more changed, but were left out because there were too many."; fi
  echo "$line"
fi
