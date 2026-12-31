#!/usr/bin/env python3
"""Turns the README, everything in docs/ and the map into a website. No Claude here.

  build.py OUT [ROOT]   writes the site to the folder OUT. Exits with 1 if a link is broken

The site follows main, and projects follow the last release. A page that changed since then
says so, which needs a checkout with every tag.

A new .md file anywhere in docs/ gets a page and a place in the menu by itself. Its first
heading is its name, and its folder is its group. Within a group, the menu follows the order of
the links in the README, then the rest. A file that starts with HIDDEN gets a page, but no place
in the menu. The links in CLAUDE.md are checked too, because Claude finds the docs through it.
Every link is relative, so the site works at any address.
Needs markdown-it-py (requirements.txt).
"""
import hashlib
import html
import os
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt

GITHUB = "https://github.com/kirktobridge/biryani"
MAP = "docs/map"
GROUPS = {"get-started": "Get started", "how-to": "How to", "look-up": "Look up", "understand": "Understand",
          "where-its-going": "Where it's going"}
HIDDEN = "<!-- not in the menu -->"
LINK = re.compile(r'\b(href|src|srcset)="([^"]*)"')


def address(source):
    """Where a file from the repo ends up on the site."""
    if source == "README.md":
        return "index.html"
    if source == MAP:
        return "map/index.html"
    path = source.removeprefix("docs/")
    return path[:-3].lower() + ".html" if path.endswith(".md") else path


def group(source):
    """The folder in docs/ is the group. One that isn't in GROUPS goes last, under its own name."""
    if source in ("README.md", MAP):
        return "Get started" if source == "README.md" else "Understand"
    folder = source.split("/")[1] if source.count("/") > 1 else "more"
    return GROUPS.get(folder, folder.replace("-", " ").capitalize())


def between(page, target):
    return posixpath.relpath(target, posixpath.dirname(page) or ".")


def read(path):
    """A page's name, its HTML, and its headings as (level, id, text)."""
    md = MarkdownIt("commonmark").enable(["table", "strikethrough"])
    tokens = md.parse(path.read_text(encoding="utf-8"))
    headings, used = [], {}
    for token, inside in zip(tokens, tokens[1:]):
        if token.type != "heading_open":
            continue
        text = "".join(t.content for t in inside.children if t.type in ("text", "code_inline"))
        # The same ids as on GitHub, so that links work in both places.
        slug = re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")
        count = used.get(slug, 0)
        used[slug] = count + 1
        slug += f"-{count}" if count else ""
        token.attrSet("id", slug)
        headings.append((int(token.tag[1]), slug, text))
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
    name = next((text for level, _, text in headings if level == 1), path.stem)
    return name, body, headings


def unreleased(root):
    """The release that projects use, and the docs that changed since. None if that can't be told."""
    def git(*arguments):
        return subprocess.run(["git", "-c", "core.quotePath=false", *arguments], cwd=root, check=True,
                              capture_output=True, text=True).stdout.split("\n")[:-1]
    if not (root / ".git").exists() or not git("tag"):
        return None
    major = subprocess.run([sys.executable, "scripts/sync-files.py", "--version"], cwd=root, check=True,
                           capture_output=True, text=True).stdout.strip()
    if major not in git("tag"):
        return "", set(git("ls-files", "README.md", "docs"))  # such as v2, before its first release
    names = git("tag", "--points-at", major, "--list", major + ".*", "--sort=-v:refname")
    return (names or [major])[0], set(git("diff", "--name-only", "--no-renames", major, "--", "README.md", "docs"))


def notice(release, source):
    """What a page says when it's ahead of the release."""
    if not release:
        return "<b>Not released yet.</b> No project uses what this page describes."
    # GitHub's own way to point at one file in a comparison.
    place = "" if source == MAP else "#diff-" + hashlib.sha256(source.encode()).hexdigest()
    return (f"<b>Newer than the current release.</b> This page changed after {release}, which is what projects "
            f'use now. Some of it may not have reached them yet. <a href="{GITHUB}/compare/{release}...main{place}">'
            "See what changed</a>")


def build(root, out):
    problems, files = [], set()
    state = unreleased(root)
    release, ahead = state or ("", set())
    if any(name in ahead for name in (MAP + "/map.js", MAP + "/status.js")):
        ahead.add(MAP)
    sources = ["README.md"] + sorted(p.relative_to(root).as_posix() for p in (root / "docs").rglob("*.md"))
    pages = {source: read(root / source) for source in sources}
    taken = {}
    for source in sources:
        if (other := taken.setdefault(address(source), source)) != source:
            problems.append(f"{source}: ends up at the same address as {other}")

    def convert(source, kind, link):
        """A link in the repo, as a link on the site."""
        if re.match(r"[a-z][a-z0-9+.-]*:|//", link, re.I):
            return link
        path, _, anchor = html.unescape(link).partition("#")
        target = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(path))) if path else source
        if target == MAP + "/index.html":
            target = MAP
        if target.startswith("..") or not (root / target).exists():
            problems.append(f"{source}: {link} doesn't exist")
            return link
        if target in pages and anchor and anchor not in [slug for _, slug, _ in pages[target][2]]:
            problems.append(f"{source}: {link} has no such heading")
        if kind != "href":
            files.add(target)
        if target in pages or target == MAP or kind != "href":
            new = between(address(source), address(target)) if path else ""
        else:
            new = f"{GITHUB}/{'tree' if (root / target).is_dir() else 'blob'}/main/{target}"
        return html.escape(new + ("#" + anchor if anchor else ""))

    # The map, the README's own order, then whatever it doesn't mention.
    menu = {name: [] for name in GROUPS.values()}
    menu["Get started"].append(("README.md", "Start here"))
    listed = [posixpath.normpath(unquote(link.partition("#")[0]))
              for kind, link in LINK.findall(pages["README.md"][1]) if kind == "href"]
    for source in dict.fromkeys([MAP] + listed + sources):
        if source == MAP:
            menu["Understand"].append((MAP, "The map"))
        elif source in pages and source != "README.md" and not pages[source][1].startswith(HIDDEN):
            menu.setdefault(group(source), []).append((source, pages[source][0]))

    if (root / "CLAUDE.md").exists():
        for _, link in LINK.findall(read(root / "CLAUDE.md")[1]):
            convert("CLAUDE.md", "href", link)

    shell = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    for source, (name, body, headings) in pages.items():
        page = address(source)
        items = []
        for title, entries in menu.items():
            if entries:
                items.append(f"<b>{html.escape(title)}</b><ul>")
                for other, label in entries:
                    items.append(f'<li><a href="{html.escape(between(page, address(other)))}"'
                                 f'{" aria-current=page" if other == source else ""}>{html.escape(label)}</a></li>')
                items.append("</ul>")
        contents = "".join(f'<li><a href="#{slug}">{html.escape(text)}</a></li>'
                           for level, slug, text in headings if level == 2)
        if contents:
            contents = f'<nav class="toc" aria-label="On this page"><b>On this page</b><ul>{contents}</ul></nav>'
        body = LINK.sub(lambda m: f'{m[1]}="{convert(source, m[1], m[2])}"', body)
        parts = {"title": html.escape(name if source == "README.md" else name + " · Biryani"),
                 "home": html.escape(between(page, "index.html")), "menu": "".join(items), "contents": contents,
                 "release": f"Projects use {release}" if release else "",
                 "notice": f'<p class="notice">{notice(release, source)}</p>' if source in ahead else "",
                 "source": f"{GITHUB}/blob/main/{html.escape(source)}", "body": body}
        target = out / page
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m[1]], shell), encoding="utf-8")

    for source in files:
        target = out / address(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / source, target)

    # The map is a page of its own. It only gets a way back.
    shutil.copytree(root / MAP, out / "map", ignore=shutil.ignore_patterns("export.js", "*.md"), dirs_exist_ok=True)
    page = out / "map/index.html"
    drawn = page.read_text(encoding="utf-8")
    if drawn.count("<main>") != 1:
        problems.append(f"{MAP}/index.html: no single <main> to put the link back in")
    top = '<a href="../index.html" style="display:inline-block;padding:8px 0;color:var(--soft)">← All docs</a>'
    if MAP in ahead:
        top += ('<p style="max-width:none;padding:10px 14px;border-radius:10px;color:var(--ink);'
                f'background:light-dark(#fffbeb,#271c06);border:1px solid light-dark(#fcd34d,#78530f)">{notice(release, MAP)}</p>')
    page.write_text(drawn.replace("<main>", "<main>" + top, 1), encoding="utf-8")
    if state is None:
        print("No tags here, so nothing says whether a page is newer than the release.")
    return problems, len(pages) + 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} isn't empty")
    root = Path(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..")).resolve()
    problems, count = build(root, out)
    print("\n".join(problems) if problems else f"Built {count} pages, and every link works.")
    sys.exit(bool(problems))
