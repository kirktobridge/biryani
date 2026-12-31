#!/usr/bin/env python3
"""Starts each project's next run when it's due, and tells the projects how much of the
Claude plan is used. The home server runs this every few minutes, through
server/biryani-timer.sh. It spends no Claude usage.

  timer.py FOLDER            starts what is due
  timer.py FOLDER --check    only says what it would do

How often is in policy.json: "every", in minutes, for one project or at the top for all.
Without it, a project isn't started from here. It reads the newest policy.json, not the
one from this version, so a change there counts right away.

FOLDER keeps the last policy.json that could be read, and when each project was started.
GH_TOKEN is a key with Actions access to every project that has "every".

Usage is only read if Claude Code is installed and signed in inside FOLDER (see docs/how-to/set-up-the-timer.md).
It goes into each project's CLAUDE_USAGE variable, which needs Variables access too.
Without it, a run asks Claude itself: scripts/claude-usage.sh.
A project that was at its "max_usage" also gets one start as soon as there is room again.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKFLOW = "build-next.yml"
LEAST = 5  # minutes. A typo must never start runs back to back.
VARIABLE = "CLAUDE_USAGE"


def say(text):
    print(f"{datetime.now().astimezone():%Y-%m-%d %H:%M} {text}", flush=True)


def read_policy(folder):
    """The newest policy.json, or the last one that worked."""
    url = os.environ.get("POLICY_URL") or \
        "https://raw.githubusercontent.com/kirktobridge/biryani/main/policy.json"
    saved = folder / "policy.json"
    try:
        with urllib.request.urlopen(url, timeout=15) as answer:
            text = answer.read().decode()
        policy = json.loads(text)
        if not isinstance(policy, dict) or not isinstance(policy.get("projects"), dict):
            raise ValueError("it has no list of projects")
        write(saved, text)
        return policy
    except (OSError, ValueError) as problem:
        if not saved.exists():
            sys.exit(f"Could not read policy.json, and there is no earlier copy: {problem}")
        say(f"Could not read the newest policy.json, so this uses the last one: {problem}")
        return json.loads(saved.read_text())


def write(path, text):
    """In one go, so that a power cut can't leave half a file."""
    new = path.with_name(path.name + ".new")
    new.write_text(text)
    new.replace(path)


def read_starts(folder):
    try:
        found = json.loads((folder / "last-starts.json").read_text())
        return {name: datetime.fromisoformat(when) for name, when in found.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}  # the worst that can happen is one start too many


def turn(moment, every):
    """Turns are counted on the clock, so 30 means on the hour and the half hour."""
    return int(moment.timestamp() // (every * 60))


def read_usage(folder):
    """(5-hour percentage, weekly percentage), or why there is no reading. Claude Code
    answers /usage itself, without using the plan. The model, tools and budget are only a
    safety net, in case a later version ever treats it as a message."""
    claude = folder / ".local/bin/claude"
    if not claude.exists():
        return "Claude Code is not installed in this folder"
    try:
        # Its home is this folder, and it never gets to see the GitHub key.
        answer = subprocess.run(
            [str(claude), "-p", "/usage", "--safe-mode", "--no-session-persistence",
             "--model", "haiku", "--tools", "", "--max-budget-usd", "0.01"],
            cwd=folder, env={"HOME": str(folder), "PATH": os.environ.get("PATH", os.defpath)},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
            timeout=60).stdout
    except (OSError, subprocess.SubprocessError) as problem:
        return f"Claude Code did not answer ({type(problem).__name__})"
    found = [re.search(rf"^\s*Current {what}:\s*(\d+)(?:\.\d+)?% used", answer, re.M)
             for what in ("session", r"week \(all models\)")]
    if not all(found):
        return "Claude Code gave no percentages. Is it still signed in?"
    return tuple(int(one[1]) for one in found)


def share_usage(name, token, usage, now):
    value = {"name": VARIABLE,
             "value": f"five_hour={usage[0]} week={usage[1]} at={int(now.timestamp())}"}
    try:
        ask(name, f"variables/{VARIABLE}", token, value, "PATCH")
    except urllib.error.HTTPError as problem:
        if problem.code != 404:
            raise
        ask(name, "variables", token, value)  # the first time


def say_once(folder, text):
    """Only when it changes. This runs every few minutes, and would fill the log."""
    saved = folder / "usage-state.txt"
    if (saved.read_text() if saved.exists() else "") != text:
        say(text)
        write(saved, text)


def limit_of(settings):
    """The same rule as in policy.sh: a typo must never lift the limit."""
    limit = settings.get("max_usage")
    return int(limit) if type(limit) in (int, float) and 1 <= limit <= 100 else 70


def read_full(folder):
    """The projects that were at their limit the last time usage could be read."""
    try:
        return {name for name in json.loads((folder / "at-limit.json").read_text())
                if isinstance(name, str)}
    except (OSError, ValueError, TypeError):
        return set()


def write_full(folder, names):
    if names != read_full(folder):
        write(folder / "at-limit.json", json.dumps(sorted(names)))


def usage_round(folder, limits, token, now):
    """Shares the reading, and returns the projects that have room again. Never a reason
    not to start a project."""
    if not (folder / ".local/bin/claude").exists():
        return []
    usage = read_usage(folder)
    if isinstance(usage, str):
        say_once(folder, f"Usage: {usage}")
        return []  # not a sign that there is room
    problems = []
    for name in limits:
        try:
            share_usage(name, token, usage, now)
        except urllib.error.HTTPError as problem:
            why = {401: "the key is wrong or has expired",
                   403: "the key has no Variables access to it",
                   404: "the key has no access to it"}.get(problem.code, problem.reason)
            problems.append(f"{name}: could not save it ({problem.code}): {why}")
        except OSError as problem:
            problems.append(f"{name}: could not reach GitHub: {problem}")
    say_once(folder, "Usage: " + ("; ".join(problems) or "read and shared with the projects"))
    full = {name for name, limit in limits.items() if max(usage) >= limit}
    room = [name for name in limits if name in read_full(folder) and name not in full]
    # These stay on the list until they are really started.
    write_full(folder, full | set(room))
    return room


def start(name, token):
    ask(name, f"workflows/{WORKFLOW}/dispatches", token, {"ref": "main", "inputs": {"timer": True}})


def ask(name, path, token, data, method="POST"):
    request = urllib.request.Request(
        f"{os.environ.get('API_URL', 'https://api.github.com')}/repos/{name}/actions/{path}",
        data=json.dumps(data).encode(), method=method,
        headers={"Authorization": f"Bearer {token}", "User-Agent": "biryani-timer",
                 "Accept": "application/vnd.github+json"})
    urllib.request.urlopen(request, timeout=30).close()


def main(arguments=None, now=None):
    options = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    options.add_argument("folder", type=Path)
    options.add_argument("--check", action="store_true")
    options = options.parse_args(arguments)
    folder, now = options.folder, now or datetime.now(timezone.utc)
    token = os.environ.get("GH_TOKEN", "")
    if not token and not options.check:
        sys.exit("There is no key. Put it in GH_TOKEN.")

    policy, starts, failed = read_policy(folder), read_starts(folder), False
    due_now, limits, room = [], {}, []
    for name, own in policy["projects"].items():
        settings = {**{k: v for k, v in policy.items() if k != "projects"},
                    **(own if isinstance(own, dict) else {})}
        every = settings.get("every")
        if every is None or every is False:
            if options.check:
                say(f"{name}: not started from here, because it has no \"every\"")
            continue
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", name) or type(every) is not int or every < LEAST:
            say(f"{name}: skipped. \"every\" must be a whole number of minutes, "
                f"{LEAST} or more, not {json.dumps(every)}")
            failed = True
            continue
        if settings.get("paused", False) is not False:
            if options.check:
                say(f"{name}: paused")
            continue
        last = starts.get(name)
        due = last is None or turn(last, every) != turn(now, every)
        if options.check:
            after = datetime.fromtimestamp((turn(now, every) + 1) * every * 60).astimezone()
            say(f"{name}: every {every} minutes, "
                + (f"last started {last.astimezone():%a %H:%M}, " if last else "never started, ")
                + ("due now" if due else f"next at {after:%a %H:%M}"))
            continue
        limits[name] = limit_of(settings)
        if due:
            due_now.append(name)

    if options.check:
        usage = read_usage(folder)
        say(f"Usage: {usage}" if isinstance(usage, str) else
            f"Usage: {usage[0]}% of the 5-hour limit, {usage[1]}% of the weekly limit")
        return 1 if failed else 0

    # First, so that the runs started below see the newest numbers.
    try:
        room = usage_round(folder, limits, token, now)
    except Exception as problem:  # whatever it is, starting projects matters more
        say(f"Usage: something went wrong: {problem}")

    for name in due_now + [name for name in room if name not in due_now]:
        try:
            start(name, token)
        except urllib.error.HTTPError as problem:
            why = {401: "the key is wrong or has expired",
                   403: "the key has no Actions access to it",
                   404: f"the key has no access to it, or it has no {WORKFLOW}",
                   422: f"its {WORKFLOW} is switched off, or can't be started by a timer",
                   }.get(problem.code, problem.reason)
            say(f"{name}: could not start it ({problem.code}): {why}")
            failed = True
        except OSError as problem:
            say(f"{name}: could not reach GitHub: {problem}")
            failed = True
        else:
            # Only now, so that a failed start is tried again next time.
            starts[name] = now
            write(folder / "last-starts.json",
                  json.dumps({n: w.isoformat() for n, w in starts.items()}, indent=2))
            if name in room:
                write_full(folder, read_full(folder) - {name})
            say(f"{name}: started" + (", because there is room again" if name in room else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
