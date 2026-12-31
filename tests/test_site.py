#!/usr/bin/env python3
"""Runs site/build.py on small made-up repos. Needs site/requirements.txt."""
import subprocess
import sys
import tempfile
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "site/build.py"
results = []


def case(name, files, want, git=None):
    root, out = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    basis = {"README.md": "# Home\n\n[Guide](docs/GUIDE.md)", "docs/GUIDE.md": "# The guide\n\n## A `b`, c\n",
             "docs/map/index.html": "<body><main></main></body>", "scripts/a.sh": "", "docs/pic.svg": "<svg/>"}
    for path, text in {**basis, **files}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    if git:
        subprocess.run(["bash", "-ec", "git init -q -b main; git config user.name t; git config user.email t@t; "
                        "git add -A; git commit -qm a; " + git], cwd=root, check=True)
    done = subprocess.run([sys.executable, BUILD, out, root], text=True, capture_output=True)
    page = lambda path: (out / path).read_text() if (out / path).exists() else ""
    good = want(done.returncode, done.stdout, page)
    results.append(good)
    if not good:
        print("FAILED:", name, done.stdout, done.stderr, page("index.html"), sep="\n")


def fails(text):
    return lambda code, said, page: code == 1 and text in said


case("a new doc shows up in the menu by itself", {"docs/new/Later.md": "# Something later"},
     lambda c, s, p: c == 0 and '<a href="new/later.html">Something later</a>' in p("index.html")
     and '<a href="../guide.html">The guide</a>' in p("new/later.html"))
case("links between docs, with a heading", {"docs/B.md": "# B\n\n[x](GUIDE.md#a-b-c) [y](../README.md) [z](map)"},
     lambda c, s, p: c == 0 and all(x in p("b.html") for x in ('href="guide.html#a-b-c"', 'href="index.html"', 'href="map/index.html"')))
case("links to anything else go to GitHub", {"docs/B.md": "# B\n\n[x](../scripts/a.sh) [y](../scripts)"},
     lambda c, s, p: c == 0 and "biryani/blob/main/scripts/a.sh" in p("b.html") and "biryani/tree/main/scripts" in p("b.html"))
case("outside links stay", {"docs/B.md": "# B\n\n[x](https://example.com/a?b=1&c=2)"},
     lambda c, s, p: c == 0 and 'href="https://example.com/a?b=1&amp;c=2"' in p("b.html"))
case("pictures come along", {"docs/B.md": '# B\n\n<img src="pic.svg">'},
     lambda c, s, p: c == 0 and p("pic.svg") == "<svg/>" and 'src="pic.svg"' in p("b.html"))
case("the map gets a way back", {}, lambda c, s, p: c == 0 and 'href="../index.html"' in p("map/index.html"))
case("a link to nothing", {"docs/B.md": "# B\n\n[x](GONE.md)"}, fails("docs/B.md: GONE.md doesn't exist"))
case("a link to a missing heading", {"docs/B.md": "# B\n\n[x](GUIDE.md#gone)"}, fails("no such heading"))
case("two docs at one address", {"docs/guide.md": "# Again"}, fails("same address"))
case("a link in an example is left alone", {"docs/B.md": '# B\n\n```\n<a href="gone">\n```\n'}, lambda c, s, p: c == 0)

case("the folder is the group", {"docs/how-to/x.md": "# Do x", "docs/new-things/y.md": "# Y"},
     lambda c, s, p: c == 0 and '<b>How to</b><ul><li><a href="how-to/x.html">Do x</a></li></ul>' in p("index.html")
     and '<b>New things</b><ul><li><a href="new-things/y.html">' in p("index.html") and "<b>Look up</b>" not in p("index.html"))
case("a page can stay out of the menu", {"docs/B.md": "<!-- not in the menu -->\n# Old"},
     lambda c, s, p: c == 0 and "Old</h1>" in p("b.html") and "b.html" not in p("index.html"))
case("a broken link in CLAUDE.md", {"CLAUDE.md": "[x](docs/GONE.md)"}, fails("CLAUDE.md: docs/GONE.md doesn't exist"))
VERSION = {"scripts/sync-files.py": "print('v1')"}
RELEASED = "git tag v1; git tag v1.0; git tag v1.1; "
NEWER = "Newer than the current release"
case("nothing changed since the release", VERSION, lambda c, s, p: c == 0 and "Projects use v1.1<" in p("index.html")
     and not any(NEWER in p(x) for x in ("index.html", "guide.html", "map/index.html")), RELEASED)
case("only the page that changed says so", VERSION,
     lambda c, s, p: c == 0 and NEWER in p("guide.html") and "changed after v1.1" in p("guide.html")
     and NEWER not in p("index.html") + p("map/index.html"), RELEASED + "echo more >> docs/GUIDE.md; git commit -qam b")
case("a new page and the map say so", {**VERSION, "docs/map/map.js": "1"},
     lambda c, s, p: c == 0 and NEWER in p("c.html") and NEWER in p("map/index.html") and NEWER not in p("guide.html"),
     RELEASED + "echo '# C' > docs/C.md; echo 2 > docs/map/map.js; git add -A; git commit -qm b")
case("going back to an earlier release", VERSION, lambda c, s, p: "changed after v1.0" in p("guide.html"),
     "git tag v1.0; echo more >> docs/GUIDE.md; git commit -qam b; git tag v1.1; git tag v1 v1.0")
case("a version that was never released", {"scripts/sync-files.py": "print('v2')"},
     lambda c, s, p: c == 0 and "Not released yet" in p("guide.html"), RELEASED)

print(f"{sum(results)} of {len(results)} cases passed")
sys.exit(not all(results))
