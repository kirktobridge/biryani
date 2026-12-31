#!/usr/bin/env bash
# Prints what a change was meant to do: the backlog items it touches, and their plans. As they are
# on main, because the change itself may rewrite them. Run it in the checkout that is reviewed.
set -euo pipefail
base=$(git merge-base origin/main HEAD)
on_main() { git show "$base:$1" 2> /dev/null || true; }
{
  git diff --name-only "$base" HEAD -- docs/backlog docs/plans | { grep '\.md$' || true; } | { grep -v '/ORDER\.md$' || true; } | while read -r file; do
    echo "$file"
    if [[ "$file" == docs/backlog/* ]]; then on_main "$file" | sed -nE 's/^plan: .*\((plans\/[^)#]+\.md).*/docs\/\1/p'; fi
  done
} | awk '!seen[$0]++' | while read -r file; do
  text=$(on_main "$file")
  if [[ -n "$text" ]]; then printf '# %s\n\n%s\n\n' "$file" "$text"; fi
done
