#!/usr/bin/env python3
"""Brings the files Biryani owns in a project up to date. Works on a folder, with no
network and no Claude, so that setting up a new project can use it too.

  sync-files.py FOLDER --repo OWNER/NAME           writes what differs
  sync-files.py FOLDER --repo OWNER/NAME --check   only says what differs
  sync-files.py --version                          prints this version, such as v1

Prints {"changed": [files], "problems": [sentences]}. What Biryani owns is in synced/:
the issue types, one marked section in CLAUDE.md, and the script that checks the project's
screens, if "screens" in .github/biryani.json is set. Nothing else is ever touched.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent.parent
SYNCED = HERE / "synced"
SCREENS = ".github/biryani/screens.cjs"  # only for projects that use it
START = re.compile(r"^<!-- biryani:start\b.*-->[ \t]*$", re.M)
END = re.compile(r"^<!-- biryani:end -->[ \t]*$", re.M)


def version():
    """The version is whatever the project templates point at, so it's set in one place."""
    text = (HERE / "templates/.github/workflows/build-next.yml").read_text()
    return re.search(r"build\.yml@(v\d+)\s", text).group(1)


def fill_in(text, values):
    filters = {
        None: lambda v: v,
        "url": lambda v: quote(v, safe=""),
        "quoted": lambda v: json.dumps(v, ensure_ascii=False)[1:-1],  # inside "..." in YAML
    }
    return re.sub(r"\{\{(\w+)(?:\|(\w+))?\}\}", lambda m: filters[m[2]](values[m[1]]), text)


def read(path):
    """The text with plain line ends, and the line ends the file really uses."""
    if not path.exists():
        return None, "\n"
    text = path.read_bytes().decode("utf-8")
    return text.replace("\r\n", "\n"), "\r\n" if "\r\n" in text else "\n"


def with_section(text, section):
    """CLAUDE.md with Biryani's section replaced, or added at the end. None if the
    markers are damaged, because then there's no telling what is Biryani's."""
    starts, ends = list(START.finditer(text)), list(END.finditer(text))
    if not starts and not ends:
        gap = "" if not text else "\n" if text.endswith("\n") else "\n\n"
        return text + gap + section + "\n"
    if len(starts) != 1 or len(ends) != 1 or ends[0].start() < starts[0].end():
        return None
    return text[: starts[0].start()] + section + text[ends[0].end():]


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("folder", nargs="?", type=Path)
    ask.add_argument("--repo")
    ask.add_argument("--check", action="store_true")
    ask.add_argument("--version", action="store_true")
    args = ask.parse_args()
    if args.version:
        print(version())
        return
    if not args.folder or not args.repo:
        ask.error("needs a folder and --repo")

    settings = json.loads((args.folder / ".github/biryani.json").read_text("utf-8"))
    name = settings.get("name") or args.repo.split("/")[-1]
    if not re.fullmatch(r"[\w .&'()+-]{1,60}", name):
        sys.exit('"name" in .github/biryani.json may only use letters, digits, spaces and .&\'()+-_')
    values = {
        "name": name,
        "repo": args.repo,
        "version": version(),
        "note": " ".join((settings.get("feedback_note") or "Leave out private details.").split()),
    }

    changed, problems = [], []
    for source in sorted(p for p in SYNCED.rglob("*") if p.is_file()):
        path = source.relative_to(SYNCED).as_posix()
        if path == SCREENS and not settings.get("screens"):
            continue
        target = args.folder / path
        wanted = fill_in(source.read_text("utf-8"), values)
        now, line_end = read(target)
        if path == "CLAUDE.md":
            wanted = with_section(now or "", wanted.rstrip("\n"))
            if wanted is None:
                problems.append(
                    "The markers around Biryani's part of `CLAUDE.md` are damaged, so it was left alone. "
                    "Delete that part, with both marker lines, and the next run adds it again."
                )
                continue
        if wanted == now:
            continue
        changed.append(path)
        if not args.check:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(wanted.replace("\n", line_end).encode("utf-8"))
    print(json.dumps({"changed": changed, "problems": problems}))


if __name__ == "__main__":
    main()
