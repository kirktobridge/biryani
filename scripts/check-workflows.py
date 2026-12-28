#!/usr/bin/env python3
"""Compares a project's workflow files with a version of Biryani. Changes nothing.

  check-workflows.py breaks NEW PROJECT [--previous OLD]
      What would stop PROJECT from running on the version in NEW. GitHub refuses to
      start such a run, and then nothing is left to tell the owner. All of these were
      tried on GitHub on 2026-12-28.
  check-workflows.py behind NEW PROJECT
      What the templates in NEW have that PROJECT doesn't use yet. It still works.

NEW and OLD are folders with a version of Biryani. PROJECT is a folder with workflow
files. Prints one sentence per finding. "breaks" exits with 1 if there are any, and with
2 if PROJECT has nothing that runs on this version, so that nobody mistakes that for a pass.
"""
import argparse
import os
import re
import sys
from pathlib import Path

import yaml

SHARED = os.environ.get("SHARED_REPO") or "kirktobridge/biryani"
LEVELS = {"none": 0, "read": 1, "write": 2}


def load(path):
    # BaseLoader keeps everything as text. Otherwise "on" turns into True.
    return yaml.load(Path(path).read_text("utf-8"), Loader=yaml.BaseLoader) or {}


def table(value):
    return value if isinstance(value, dict) else {}


def triggers(workflow):
    on = workflow.get("on") or {}
    if isinstance(on, str):
        on = [on]
    return on if isinstance(on, dict) else {name: {} for name in on}


def calls(folder):
    """Every job that runs one of Biryani's shared workflows."""
    pattern = re.compile(rf"{re.escape(SHARED)}/\.github/workflows/([\w.-]+)@(\S+)", re.I)
    for path in sorted(p for p in Path(folder).glob("*.y*ml")):
        workflow = load(path)
        for name, job in table(workflow.get("jobs")).items():
            match = pattern.fullmatch(table(job).get("uses") or "")
            if match:
                yield {"file": path.name, "workflow": workflow, "job": job, "shared": match[1], "ref": match[2]}


def version(folder):
    return next(c["ref"] for c in calls(Path(folder) / "templates/.github/workflows") if c["shared"] == "build.yml")


def level(permissions, scope):
    if permissions in ("read-all", "write-all"):
        return LEVELS[permissions.split("-")[0]]
    return LEVELS[table(permissions).get(scope, "none")]


def allowed(call):
    return call["job"].get("permissions", call["workflow"].get("permissions"))


def needed(folder, shared):
    """(job, permissions) for each job of a shared workflow that names its own."""
    workflow = load(Path(folder) / ".github/workflows" / shared)
    for name, job in table(workflow.get("jobs")).items():
        permissions = job.get("permissions", workflow.get("permissions"))
        if permissions is not None:
            yield name, permissions
        if job.get("uses", "").startswith("./"):
            yield from needed(folder, Path(job["uses"]).name)


def scopes(permissions):
    # "read-all" asks for everything, so compare it on one that no project gives.
    return table(permissions) or (["everything"] if permissions in ("read-all", "write-all") else [])


def sent_inputs(folder):
    """What start-next.sh fills in when it starts the project's build workflow."""
    text = "".join(p.read_text("utf-8") for p in sorted((Path(folder) / "scripts").glob("*.sh")))
    return set(re.findall(r"inputs\[(\w+)\]", text))


def dispatch_inputs(call):
    return table(table(triggers(call["workflow"]).get("workflow_dispatch")).get("inputs"))


def breaks(new, project, previous):
    found = []
    ours = [c for c in calls(project) if c["ref"] == version(new)]
    for call in ours:
        file, shared = call["file"], call["shared"]
        path = Path(new) / ".github/workflows" / shared
        if not path.exists() or "workflow_call" not in triggers(load(path)):
            found.append(f"{file} runs {shared}, which this version doesn't have.")
            continue
        contract = table(triggers(load(path)).get("workflow_call"))

        inputs, given = table(contract.get("inputs")), table(call["job"].get("with"))
        for name in given:
            if name not in inputs:
                found.append(f"{file} fills in \"{name}\", which {shared} doesn't know.")
        for name, spec in inputs.items():
            # GitHub wants a required input even when it has a default.
            if table(spec).get("required") == "true" and name not in given:
                found.append(f"{shared} requires the input \"{name}\", which {file} doesn't fill in.")
        old = Path(previous) / ".github/workflows" / shared if previous else None
        if old and old.exists():
            before = table(table(triggers(load(old)).get("workflow_call")).get("inputs"))
            for name in given:
                was, now = table(before.get(name)).get("type"), table(inputs.get(name)).get("type")
                if was and now and was != now:
                    found.append(f"{shared} wants \"{name}\" as {now} instead of {was}, and {file} fills it in.")

        secrets, passed = table(contract.get("secrets")), call["job"].get("secrets")
        if passed != "inherit":
            for name in table(passed):
                if name not in secrets:
                    found.append(f"{file} passes the secret {name}, which {shared} doesn't know.")
            for name, spec in secrets.items():
                if table(spec).get("required") == "true" and name not in table(passed):
                    found.append(f"{shared} requires the secret {name}, which {file} doesn't pass.")

        if allowed(call) is None:
            found.append(f"{file} doesn't say which permissions it gives {shared}, so this can't be checked.")
        else:
            # Even a job that would be skipped counts.
            for name, permissions in needed(new, shared):
                for scope in scopes(permissions):
                    want = level(permissions, scope)
                    if want > level(allowed(call), scope):
                        text = {1: "read", 2: "write"}[want]
                        found.append(f"{shared} needs the permission \"{scope}: {text}\", which {file} doesn't give.")

        if shared == "build.yml":
            for name in sorted(sent_inputs(new) - set(dispatch_inputs(call))):
                found.append(f"This version starts {file} with \"{name}\", which that file doesn't accept.")
    return list(dict.fromkeys(found)), bool(ours)


def behind(new, project):
    found = []
    theirs = {c["shared"]: c for c in calls(project)}
    for model in calls(Path(new) / "templates/.github/workflows"):
        call = theirs.get(model["shared"])
        if not call:
            found.append(f"No workflow file uses `{model['shared']}`.")
            continue
        file = call["file"]
        if call["ref"] != model["ref"]:
            found.append(f"`{file}` points at `{call['ref']}` instead of `{model['ref']}`.")
        for scope in scopes(model["job"].get("permissions")):
            want = level(model["job"]["permissions"], scope)
            if want > level(allowed(call), scope):
                found.append(f"`{file}` doesn't give the permission `{scope}: {'read' if want == 1 else 'write'}`.")
        for key, what in (("with", "input"), ("secrets", "secret")):
            if call["job"].get(key) == "inherit":
                continue
            for name in table(model["job"].get(key)):
                if name not in table(call["job"].get(key)):
                    found.append(f"`{file}` doesn't pass the {what} `{name}`.")
        for name in dispatch_inputs(model):
            if name not in dispatch_inputs(call):
                found.append(f"`{file}` has no `{name}` box when you start it by hand.")
        have = triggers(call["workflow"])
        for event, spec in triggers(model["workflow"]).items():
            if event == "schedule":  # a project may well keep its own time, or none
                continue
            if event not in have:
                found.append(f"`{file}` doesn't start on `{event}`.")
                continue
            wanted, types = table(spec).get("types") or [], table(have[event]).get("types")
            if types is not None and set(wanted) - set(types):
                found.append(f"`{file}` doesn't start when `{event}` are {', '.join(sorted(set(wanted) - set(types)))}.")
    return found


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("what", choices=["breaks", "behind"])
    ask.add_argument("new")
    ask.add_argument("project")
    ask.add_argument("--previous")
    args = ask.parse_args()
    if args.what == "behind":
        print("\n".join(behind(args.new, args.project)))
        return
    found, any_calls = breaks(args.new, args.project, args.previous)
    if found:
        print("\n".join(found))
        sys.exit(1)
    if not any_calls:
        sys.exit(2)


if __name__ == "__main__":
    main()
