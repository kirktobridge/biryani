#!/usr/bin/env python3
"""Has the map in docs/map been reviewed since the machinery last changed? No Claude here,
and nothing about what the map says: that takes judgment (see SKILL.md next to this file).

  map-check.py [BASE] [HEAD]   checks the commits in HEAD that aren't in BASE
                               (origin/main and HEAD if left out). Exits with 1 if not
  map-check.py --hook          the same, before Claude pushes. .claude/settings.json calls it

A review leaves a line in a commit message, which covers that commit and the ones before it:

  Map: updated, <what>
  Map: no change, <why>
"""
import json
import re
import subprocess
import sys

# Everything is machinery except this, so that something new counts from its first day.
IGNORE = ("docs/", "tests/", "compat/", ".claude/", "README.md", "CLAUDE.md")
MAP = ("docs/map/map.js", "docs/map/status.js")
STAMP = re.compile(r"^Map: (updated|no change), (\S.{9,})$", re.M)


def git(*arguments, folder=None):
    return subprocess.run(["git", "-c", "core.quotePath=false", *arguments], cwd=folder, check=True,
                          capture_output=True, text=True, errors="replace").stdout


def machinery(names):
    return [name for name in names.splitlines()
            if name and not any(name.startswith(x) if x.endswith("/") else name == x for x in IGNORE)]


def review(base, head, folder=None):
    """What still needs a review, the stamps so far, and stamps that don't hold."""
    if not machinery(git("diff", "--name-only", "--no-renames", f"{base}...{head}", folder=folder)):
        return [], [], []
    waiting, stamps, wrong, redrawn = [], [], [], False
    # Merges are left out: what came from main was reviewed there.
    for commit in git("rev-list", "--reverse", "--topo-order", "--no-merges", f"{base}..{head}", folder=folder).split():
        names = git("diff-tree", "--root", "--no-commit-id", "--name-only", "--no-renames", "-r", commit, folder=folder)
        waiting += [name for name in machinery(names) if name not in waiting]
        redrawn = redrawn or any(name in MAP for name in names.splitlines())
        for kind, why in STAMP.findall(git("log", "-1", "--format=%B", commit, folder=folder)):
            if kind == "updated" and not redrawn:
                wrong.append(f'{commit[:7]} says "Map: updated", but the map did not change.')
                continue
            stamps.append(f"Map: {kind}, {why.strip()}")
            waiting, redrawn = [], False
    return waiting, stamps, wrong


def explain(waiting, wrong):
    return "\n".join([
        "The map in docs/map has not been reviewed since these changed:",
        *(f"  {name}" for name in waiting), *wrong,
        "Follow .claude/skills/update-map/SKILL.md. It ends with a stamp in a commit message."])


def hook():
    """Exit code 2 stops the push, and Claude reads why. Anything unexpected lets it through:
    the check on GitHub still catches it."""
    call = json.load(sys.stdin)
    command = call.get("tool_input", {}).get("command", "")
    # Without what's in quotes: a commit message may talk about pushing.
    command = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", '""', command)
    git_does = r"\bgit(?:\s+-[cC]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*\s+"
    push = re.search(git_does + r"push\b(?![^;&|\n]*(?:--delete|\s-d\s))", command)
    if not push:
        return 0
    folder = git("rev-parse", "--show-toplevel", folder=call.get("cwd")).strip()
    git("cat-file", "-e", "HEAD:docs/map/map.js", folder=folder)  # another project: not ours to check
    if re.search(git_does + r"commit\b", command[:push.start()]) and (
            machinery(git("diff", "--name-only", "HEAD", folder=folder)
                      + git("ls-files", "--others", "--exclude-standard", folder=folder))):
        print("Commit first, and push in a separate command, so that the map can be checked in between.",
              file=sys.stderr)
        return 2
    waiting, _, wrong = review("origin/main", "HEAD", folder)
    if waiting:
        print(explain(waiting, wrong), file=sys.stderr)
        return 2
    return 0


def main():
    if sys.argv[1:] == ["--hook"]:
        try:
            return hook()
        except (subprocess.CalledProcessError, ValueError, OSError, AttributeError):
            return 0
    base, head = (sys.argv[1:] + ["origin/main", "HEAD"][len(sys.argv) - 1:])[:2]
    waiting, stamps, wrong = review(base, head)
    if waiting:
        print(explain(waiting, wrong))
        return 1
    print("\n".join(stamps) or "Nothing here needs a look at the map.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
