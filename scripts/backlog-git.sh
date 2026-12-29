# git, but it merges docs/BACKLOG.md item by item: see merge-backlog.py. Other scripts
# source this file and use it for whatever merges: backlog_git merge ...
# shellcheck shell=bash
backlog_git() {
  local here
  here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
  git -c core.attributesFile="$here/backlog.gitattributes" \
    -c merge.biryani-backlog.name='item by item' \
    -c merge.biryani-backlog.driver="python3 '$here/merge-backlog.py' %O %A %B" "$@"
}
