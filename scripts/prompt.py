#!/usr/bin/env python3
"""Prints one of the prompts in prompts/, with its blanks filled in. No Claude here.

  prompt.py NAME             prints prompts/NAME.md
  prompt.py NAME --as WORD   hands it to the next steps of the workflow, as the output WORD

{{BRANCH}} in the text becomes the variable BRANCH. An empty one is fine, but one that isn't set
stops the run: better than sending Claude half a sentence.
What each prompt is for: docs/look-up/prompts.md
"""
import os
import re
import sys
import uuid
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
BLANK = re.compile(r"\{\{([A-Z_]+)\}\}")


def fill(name, values):
    """All blanks at once, so that what goes in one is never read as another blank."""
    text = (PROMPTS / f"{name}.md").read_bytes().decode("utf-8")
    missing = sorted({blank for blank in BLANK.findall(text) if blank not in values})
    if missing:
        sys.exit(f"::error::prompts/{name}.md needs {', '.join(missing)}, and nothing fills that in.")
    return BLANK.sub(lambda blank: values[blank[1]], text)


def main():
    arguments = sys.argv[1:]
    if len(arguments) not in (1, 3) or arguments[1:2] not in ([], ["--as"]):
        sys.exit("usage: prompt.py NAME [--as WORD]")
    text = fill(arguments[0], os.environ)
    if len(arguments) == 1:
        sys.stdout.buffer.write(text.encode("utf-8", "surrogateescape"))
        return
    end = f"end-{uuid.uuid4()}"
    with open(os.environ["GITHUB_OUTPUT"], "ab") as out:
        out.write(f"{arguments[2]}<<{end}\n{text}\n{end}\n".encode("utf-8", "surrogateescape"))


if __name__ == "__main__":
    main()
