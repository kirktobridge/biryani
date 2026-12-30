#!/usr/bin/env bash
# Before a pull request that passed is merged after all: did items land on main that its own
# new items were never compared with? Then this puts both in .feedback/compare.md for Claude,
# and says up to which commit. Usually there is nothing, and no Claude. Run it in a checkout
# of the project. SHA is the pull request's commit.
set -euo pipefail
url="${PROJECT_URL:-https://github.com/$GITHUB_REPOSITORY.git}"
if ! git cat-file -e "$SHA^{commit}" 2> /dev/null; then git fetch --quiet "$url" "$SHA"; fi
main=$(git rev-parse HEAD)
news=$("$BIRYANI/scripts/backlog.py" news "$(git merge-base "$main" "$SHA")" "$main" "$SHA")
if [[ -z "$news" ]]; then echo 'Nothing to compare.'; exit 0; fi
mkdir -p .feedback
if ! grep -qxF '.feedback/' .git/info/exclude 2> /dev/null; then echo '.feedback/' >> .git/info/exclude; fi
printf '%s\n' "$news" > .feedback/compare.md
grep '^## ' .feedback/compare.md
echo "seen=$main" >> "$GITHUB_OUTPUT"
