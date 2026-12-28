#!/usr/bin/env python3
"""Starts each project's next run when it's due. The home server runs this every few
minutes, through server/biryani-timer.sh. No Claude needed.

  timer.py FOLDER            starts what is due
  timer.py FOLDER --check    only says what it would do

How often is in policy.json: "every", in minutes, for one project or at the top for all.
Without it, a project isn't started from here. It reads the newest policy.json, not the
one from this version, so a change there counts right away.

FOLDER keeps the last policy.json that could be read, and when each project was started.
GH_TOKEN is a key with Actions access to every project that has "every".
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORKFLOW = "build-next.yml"
LEAST = 5  # minutes. A typo must never start runs back to back.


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


def start(name, token):
    request = urllib.request.Request(
        f"{os.environ.get('API_URL', 'https://api.github.com')}/repos/{name}"
        f"/actions/workflows/{WORKFLOW}/dispatches",
        data=json.dumps({"ref": "main", "inputs": {"timer": True}}).encode(), method="POST",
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
        if not due:
            continue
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
            say(f"{name}: started")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
