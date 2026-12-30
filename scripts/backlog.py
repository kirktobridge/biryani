#!/usr/bin/env python3
"""The backlog as one file per item. No Claude, and the only thing that writes
docs/BACKLOG.md in projects that have "backlog": "files" in .github/biryani.json.

  docs/backlog/B-17.md     one item: a strict header that scripts read, then text for people
  docs/backlog/ORDER.md    the owner's own order, "- B-17" per line. The rest is ranked here
  docs/BACKLOG.md          written from those, in the format it always had

  backlog.py check [--chat]          what's wrong in this folder, one per line. Fails if any
  backlog.py table [REV]             the table, from this folder or a commit, in either format
  backlog.py land TREE MAIN MINE     finishes a combination of two commits: gives out numbers,
                                     fills in dates, writes the table. Prints the new tree
  backlog.py tidy|convert|back REV   the same for main by itself, and from and to one table
  backlog.py news SEEN MAIN MINE     the new items in MINE, next to what landed on main since SEEN.
                                     Nothing if there is nothing to compare
  backlog.py held MAIN MINE OTHER    exits with 4 if MINE finishes an item that OTHER, which has
                                     not landed yet, puts on hold or drops
  backlog.py reread [ID]             what the item to build next needs that was finished after its
                                     plan was written. Run it in a checkout of main

land, tidy, convert and back exit with 2 and a reason if it can't be right, and with 4 if an
item was put on hold while it was being built. CHAT=yes: refuse what would need a question.
NUMBERS: a file for the numbers that were given out. SAME: a file with the new items that mean
the same as another one, as [{"new": "new-rows", "same_as": "B-12"}]. They land on hold. A new item is docs/backlog/new-SOME-WORDS.md.
It's called that everywhere until it lands, and only then becomes B-something.
"""
import datetime, json, os, re, subprocess, sys, tempfile

DIR, ORDER, TABLE = 'docs/backlog/', 'docs/backlog/ORDER.md', 'docs/BACKLOG.md'
ID = r'(?:B-\d{2,}|new-[a-z0-9]+(?:-[a-z0-9]+)*)'
KEYS = ['id', 'title', 'status', 'type', 'size', 'plan', 'feedback', 'depends_on', 'needs_you', 'written', 'finished', 'reason']
NOTE = ('<!-- biryani:generated -->\n**A script writes this page** from the files in [backlog/](backlog/), so don\'t edit it.\n'
        'To change something, tell a chat with Claude.\n')
OPEN, DONE = '## Open', '## Done'


class Wrong(Exception):
    code = 2


class Held(Wrong):
    code = 4


def git(*args, data=None, env=None):
    done = subprocess.run(['git', *args], input=data, capture_output=True, env={**os.environ, **(env or {})})
    if done.returncode:
        raise RuntimeError(f'git {args[0]}: {done.stderr.decode()}')
    return done.stdout


def from_git(rev, *paths):
    """{path: text} of a commit or tree. Files that aren't text are left out."""
    found = {}
    for line in git('ls-tree', '-r', '-z', rev, '--', *paths).split(b'\0'):
        if line:
            info, path = line.split(b'\t', 1)
            found[path.decode()] = info.split()[2]
    names = [p for p in found if p.endswith('.md')]
    out, at, files = git('cat-file', '--batch', data=b'\n'.join(found[p] for p in names) + b'\n') if names else b'', 0, {}
    for path in names:
        end = out.index(b'\n', at)
        size = int(out[at:end].split()[2])
        files[path] = out[end + 1:end + 1 + size].decode('utf-8', 'replace').replace('\r\n', '\n')
        at = end + size + 2
    return files, set(found)


def from_folder():
    files, there = {}, set()
    for top, _, names in os.walk('docs'):
        for name in names:
            path = f'{top}/{name}'
            there.add(path)
            if path == TABLE or path.startswith((DIR, 'docs/plans/')) and name.endswith('.md'):
                files[path] = open(path, encoding='utf-8', errors='replace').read()
    return files, there


def write_tree(tree, changes):
    """The tree with these files changed. None deletes one."""
    with tempfile.TemporaryDirectory() as scratch:
        env = {'GIT_INDEX_FILE': f'{scratch}/index'}
        git('read-tree', tree, env=env)
        lines = []
        for path, text in changes.items():
            blob = git('hash-object', '-w', '--stdin', data=text.encode()).decode().strip() if text is not None else '0' * 40
            lines.append(f'{"100644" if text is not None else "0"} {blob}\t{path}\0')
        git('update-index', '-z', '--index-info', data=''.join(lines).encode(), env=env)
        return git('write-tree', env=env).decode().strip()


# ---- One item ----

def read_item(text):
    """(header, what's wrong with it)"""
    header, wrong = {}, []
    lines = text.split('\n')
    if lines[0] != '---' or '---' not in lines[1:]:
        return header, ['it must start with a header between two lines of ---']
    for line in lines[1:lines.index('---', 1)]:
        key, colon, value = line.partition(':')
        if not colon or key not in KEYS:
            wrong.append(f'"{line}" is not one of: {", ".join(KEYS)}')
        elif key in header:
            wrong.append(f'{key} is there twice')
        else:
            header[key] = value.strip()
    return header, wrong


def put(text, **fields):
    """The item with these header fields set, and the rest left exactly as it is. '' removes one."""
    lines = text.split('\n')
    end = lines.index('---', 1)
    old = {line.partition(':')[0]: line for line in lines[1:end]}
    old.update({k: f'{k}: {v}' if v else '' for k, v in fields.items()})
    return '\n'.join(['---', *(old[k] for k in KEYS if old.get(k)), *lines[end:]])


def number(i):
    return (0, int(i[2:])) if i.startswith('B-') else (1, i)


class Backlog:
    def __init__(self, files, there):
        self.files, self.there, self.items, self.bad = files, there, {}, []
        for path in sorted(p for p in files if p.startswith(DIR) and p != ORDER):
            name = path[len(DIR):-3]
            header, wrong = read_item(files[path])
            self.bad += [f'{path}: {w}' for w in wrong]
            if not re.fullmatch(ID, name):
                self.bad.append(f'{path}: call it B-17.md, or new-some-words.md for a new item')
            else:
                if header.get('id') != name:
                    self.bad.append(f'{path}: its id must be {name}, like the file')
                self.items[name] = header
        self.order = []
        for n, line in enumerate(files.get(ORDER, '').split('\n'), 1):
            if re.match(r'\s*[-*\d]', line):
                found = re.fullmatch(rf'- ({ID})\s*', line)
                if not found:
                    self.bad.append(f'{ORDER}, line {n}: only "- B-17", one per line')
                elif found[1] in self.order:
                    self.bad.append(f'{ORDER}, line {n}: {found[1]} is there twice')
                else:
                    self.order.append(found[1])

    def needs(self, i):
        return [d for d in re.split(r'\s*,\s*', self.items.get(i, {}).get('depends_on', '')) if d]

    def status(self, i):
        return self.items.get(i, {}).get('status')

    def open(self):
        return [i for i in self.items if self.status(i) == 'open']

    def circle(self):
        """The items that wait for each other, or nothing."""
        done, path = set(), []

        def walk(i):
            if i in path:
                return path[path.index(i):] + [i]
            if i in done:
                return None
            path.append(i)
            for d in self.needs(i):
                found = walk(d)
                if found:
                    return found
            done.add(path.pop())
        for i in self.items:
            path.clear()
            found = walk(i)
            if found:
                return found

    def orphans(self):
        """Open items that need something that was dropped, and don't ask about it yet."""
        return {i: gone for i in self.open() if not self.items[i].get('needs_you')
                for gone in [[d for d in self.needs(i) if self.status(d) == 'dropped']] if gone}

    def problems(self, chat=False):
        yield from self.bad
        for i, h in self.items.items():
            at = f'{DIR}{i}.md:'
            allowed = {'status': ('open', 'done', 'dropped'), 'size': ('S', 'M', 'L'), 'type': ('', 'fix'), 'feedback': ('', 'ask')}
            for key, values in allowed.items():
                if key == 'size' and h.get('status') != 'open' and not h.get(key):
                    continue
                if h.get(key, '') not in values:
                    yield f'{at} {key} must be {" or ".join(v or "left out" for v in values)}, not "{h.get(key, "")}"'
            if not h.get('title'):
                yield f'{at} it has no title'
            for key, value in h.items():
                if '|' in value:
                    yield f'{at} {key} can\'t contain "|"'
            for key in ('written', 'finished'):
                try:
                    if h.get(key) and not re.fullmatch(r'\d{4}-\d\d-\d\d', h[key]):
                        raise ValueError
                    datetime.date.fromisoformat(h.get(key) or '2026-01-01')
                except ValueError:
                    yield f'{at} {key} must be a date like 2026-01-31'
            if h.get('status') == 'dropped' and not h.get('reason'):
                yield f'{at} it was dropped, so say why under reason'
            if h.get('status') == 'open' and (h.get('finished') or h.get('reason')):
                yield f'{at} it is open, so it has no finished or reason'
            link = re.search(r'\((plans/[^)#]+)', h.get('plan', ''))
            if h.get('plan') and not (link and f'docs/{link[1]}' in self.there):
                yield f'{at} plan must be a link to a file that exists, such as [Plan](plans/calendar-rows.md)'
            for d in self.needs(i):
                if not re.fullmatch(ID, d):
                    yield f'{at} depends_on holds only IDs with commas, not "{d}"'
                elif d not in self.items:
                    yield f'{at} it depends on {d}, which doesn\'t exist'
                elif h.get('status') == 'done' and self.status(d) == 'open':
                    yield f'{at} it can\'t be done before {d}, which it depends on'
        circle = self.circle()
        if circle:
            yield f'{DIR} these wait for each other: {" -> ".join(circle)}'
        for i in self.order:
            if i not in self.items:
                yield f'{ORDER}: {i} doesn\'t exist'
        if chat:
            for i, gone in self.orphans().items():
                yield (f'{DIR}{i}.md: it needs {" and ".join(gone)}, which was dropped. Ask the user: drop {i} too, '
                       f'build it without (take it out of depends_on), or keep {" and ".join(gone)}?')

    def ranked(self):
        """What to build first: the owner's order, then fixes, then what the most others wait
        for, then small before large, then the oldest. What an item needs always goes before it."""
        waiting = self.open()
        behind = {i: set() for i in waiting}
        for i in waiting:
            todo, seen = self.needs(i), set()
            while todo:
                d = todo.pop()
                if d not in seen:
                    seen.add(d)
                    todo += self.needs(d)
                    if d in behind:
                        behind[d].add(i)
        rank = lambda i: (self.items[i].get('type') != 'fix', -len(behind[i]), 'SML'.find(self.items[i].get('size') or 'L'), number(i))
        result = []

        def add(i):
            if i in result or i not in behind:
                return
            for d in sorted(self.needs(i), key=lambda d: (rank(d) if d in behind else ())):
                add(d)
            result.append(i)
        for i in self.order + sorted(waiting, key=rank):
            add(i)
        return result

    def rows(self, plain=False):
        """The rows of both tables: {'open': [...], 'done': [...]}, each a list of cells"""
        opened = []
        ranked = self.ranked()
        for i in ranked:
            h = self.items[i]
            # Not a question, so nobody is asked, but whatever is under "Needs you" isn't built yet.
            first = [d for d in self.needs(i) if self.status(d) == 'open']
            if plain:  # one table has no dependencies: the order takes care of it, unless one is stuck
                first = [d for d in first if self.items[d].get('needs_you')]
            wait = f'After {", ".join(first)}' if first else ''
            opened.append([i, h['title'], h.get('size', ''), h.get('plan', ''), h.get('feedback', ''), h.get('needs_you') or wait])
        ended = sorted((i for i in self.items if self.status(i) in ('done', 'dropped')), key=lambda i: (self.items[i].get('finished', ''), number(i)))
        closed = [[i, h['title'], h.get('plan', ''), f'✅ {h.get("finished", "")}' if h['status'] == 'done' else f'✂️ {h.get("reason", "")}']
                  for i in ended for h in [self.items[i]]]
        return {'open': opened, 'done': closed}

    def table(self, plain=False):
        text, _ = split(self.files[TABLE])
        text = text.replace(NOTE + '\n', '').replace(NOTE, '')
        if not plain:
            head, line, rest = text.partition('\n')
            text = f'{head}{line}\n{NOTE}\n{rest.lstrip(chr(10))}'
        for name, rows in self.rows(plain).items():
            text = text.replace(f'\0{name}\n', ''.join('|' + ''.join(f' {c} |' if c else ' |' for c in r) + '\n' for r in rows))
        return text


def split(text):
    """docs/BACKLOG.md without its rows, and the rows as cells"""
    rest, rows, table = [], {'open': [], 'done': []}, None
    for line in text.splitlines(keepends=True):
        if line.startswith('## '):
            table = {OPEN: 'open', DONE: 'done'}.get(line.strip())
        if table and re.match(r'\|\s*B-\d', line):
            rows[table].append([c.strip() for c in line.strip().removesuffix('|').split('|')[1:]])
            continue
        rest.append(line if line.endswith('\n') else line + '\n')
        if table and re.match(r'\|[\s:|-]+\|\s*$', line) and f'\0{table}\n' not in rest:
            rest.append(f'\0{table}\n')
    if any(rest.count(f'\0{t}\n') != 1 for t in rows):
        raise Wrong('docs/BACKLOG.md has no "## Open" or no "## Done" table.')
    return ''.join(rest), rows


# ---- What happens when something lands ----

def finish(files, there, today, texts=(), old=None, chat=False):
    """Gives out numbers, fills in what a script can fill in, and writes the table.
    Returns the files that changed. texts: other files that may name the new items.
    old: the backlog before this change, to see what it drops."""
    now, notes = dict(files), []
    log = Backlog(files, there)
    news = sorted((i for i in log.items if i.startswith('new-')), key=lambda i: (log.order.index(i) if i in log.order else 1e9, i))
    # Numbers are never used again, so what's finished or dropped counts too.
    free = max([int(i[2:]) for i in log.items if i.startswith('B-')] or [0]) + 1
    names = {i: f'B-{n:02}' for n, i in enumerate(news, free)}
    if names:
        # The longest first, and never a part of a longer name.
        pattern = re.compile(rf'(?<![\w-])({"|".join(sorted(map(re.escape, names), key=len, reverse=True))})(?![\w-])')
        for path in [p for p in now if p.startswith(DIR)] + list(texts):
            now[path] = pattern.sub(lambda m: names[m[1]], now[path])
        for name, given in names.items():
            now[f'{DIR}{given}.md'] = now.pop(f'{DIR}{name}.md')
            notes.append(f'- {given}: {log.items[name].get("title")}')
        there = (there - {f'{DIR}{i}.md' for i in names}) | {f'{DIR}{i}.md' for i in names.values()}
    log = Backlog(now, there)
    wrong = list(log.problems())
    if wrong:
        raise Wrong('The backlog does not add up:\n' + '\n'.join(f'- {w}' for w in wrong))
    for i, h in log.items.items():
        path = f'{DIR}{i}.md'
        if i in names.values() and not h.get('written'):
            now[path] = put(now[path], written=today)
        # Something dropped long ago may have no date, and today isn't it.
        if not h.get('finished') and (h['status'] == 'done' or h['status'] == 'dropped' and old and old.status(i) == 'open'):
            now[path] = put(now[path], finished=today)
    if chat and log.orphans():  # the user is there to answer
        raise Wrong('\n'.join(w for w in log.problems(chat=True)))
    for i, gone in log.orphans().items():
        what = ' and '.join(f'{d} ({log.items[d]["title"]})' for d in gone)
        now[f'{DIR}{i}.md'] = put(now[f'{DIR}{i}.md'], needs_you=f'This needs {what}, which was dropped. What now? '
                                  f'Options: Drop this too; Build this without it; Bring {" and ".join(gone)} back')
    now[TABLE] = Backlog(now, there).table()
    changes = {p: now.get(p) for p in {*files, *now} if files.get(p) != now.get(p)}
    return changes, notes


def on_files(there):
    return ORDER in there


def together(tree, main, mine):
    """What git can't see when it combines two changes."""
    base = git('merge-base', main, mine).decode().split()[0]
    before, theirs, ours = (from_git(r, 'docs/backlog', 'docs/plans', TABLE) for r in (base, main, mine))
    if not on_files(ours[1]):
        raise Wrong(f'main keeps one file per item in docs/backlog/ now. Make this change there, and leave {TABLE} as it is on main.')
    if ours[0].get(TABLE) != before[0].get(TABLE):
        raise Wrong(f'{TABLE} is written by a script. Put it back as it is on main, and change the files in docs/backlog/.')
    changed = lambda side, p: side[0].get(p) != before[0].get(p)
    gone = [p for p in theirs[0] if p.startswith(DIR) and p not in ours[0] and p in before[0]]
    if gone:
        raise Wrong(f'{", ".join(gone)} was deleted. An item stays: use status: dropped, with a reason.')
    was, now, new = (Backlog(*s) for s in (before, theirs, ours))
    for i, h in new.items.items():
        path = f'{DIR}{i}.md'
        ends = h.get('status') != 'open' and was.status(i) == 'open'
        if ends and now.items.get(i, {}).get('needs_you') and changed(theirs, path):
            raise Held(f'{i} was put on hold, or got a question, while it was being built: "{now.items[i]["needs_you"]}"')
        if changed(ours, path) and changed(theirs, path) and ours[0].get(path) != theirs[0].get(path):
            raise Wrong(f'{i} was changed on main as well. Read {path} as it is on main now, and make this change fit it.')
        link = re.search(r'\((plans/[^)#]+)', h.get('plan', ''))
        plan = link and f'docs/{link[1]}'
        if ends and plan and changed(theirs, plan) and ours[0].get(plan) != theirs[0].get(plan):
            raise Wrong(f'{plan}, the plan of {i}, was changed on main while this was built. Read it as it is on main now, and make this change fit it.')


def news(seen, main, mine):
    """What nobody has compared yet: the new items of a change, next to the ones that landed
    on main since SEEN. Comparing them by meaning takes Claude, so this only collects."""
    base = git('merge-base', main, mine).decode().split()[0]
    (before, _), (known, _), (now, there), (ours, mine_there) = (from_git(r, 'docs/backlog', 'docs/plans') for r in (base, seen, main, mine))
    if not on_files(there) or not on_files(mine_there):
        return ''
    was, known, new, log = (Backlog(f, set()) for f in (before, known, ours, now))
    added = [i for i in new.open() if i not in was.items and i not in log.items]
    landed = [i for i in log.items if log.items[i].get('title') != known.items.get(i, {}).get('title')]
    if not added or not landed:
        return ''

    def tell(side, files, ids):
        for i in ids:
            h = side.items[i]
            text = files[f'{DIR}{i}.md'].split('\n---', 1)[-1].strip()
            link = re.search(r'\((plans/[^)#]+)', h.get('plan', ''))
            plan = files.get(f'docs/{link[1]}', '') if link else ''
            yield f'## {i}: {h.get("title")} ({h.get("status")})\n\n' + ''.join(f'{t[:1500]}\n\n' for t in (text, plan) if t)
    return ('# New in this change\n\n' + ''.join(tell(new, ours, added))
            + '# Landed on main in the meantime\n\n' + ''.join(tell(log, now, landed)))


def held(main, mine, other):
    """A hold counts from the moment its pull request is open, not only once it has landed."""
    base = git('merge-base', main, mine).decode().split()[0]
    was, now, ours, theirs = (Backlog(*from_git(r, 'docs/backlog')) for r in (base, main, mine, other))
    for i in ours.items:
        if ours.status(i) == 'open' or was.status(i) != 'open' or i not in theirs.items:
            continue
        why = theirs.items[i].get('needs_you')
        if why and why != now.items.get(i, {}).get('needs_you') and why != was.items[i].get('needs_you'):
            raise Held(f'a chat is putting {i} on hold: "{why}"')
        if theirs.status(i) == 'dropped' and now.status(i) != 'dropped' and ours.status(i) != 'dropped':
            raise Held(f'a chat is dropping {i}: "{theirs.items[i].get("reason", "")}"')


def reread(item=None):
    """A plan describes the app as it was. If something the item needs shipped after the plan
    was last changed, the builder has to check the plan against that first."""
    files, there = from_folder()
    if not on_files(there):
        return ''
    log = Backlog(files, there)
    item = item or next((r[0] for r in log.rows()['open'] if not r[5]), None)
    if item not in log.items:
        return ''

    def last(path, *more):
        """When it last changed on main: (commit, seconds, day)"""
        found = git('log', '--first-parent', '-m', '-1', '--format=%H %ct %cs', *more, '--', path).decode().split()
        return (found[0], int(found[1]), found[2]) if found else None
    link = re.search(r'\((plans/[^)#]+)', log.items[item].get('plan', ''))
    text = f'docs/{link[1]}' if link else f'{DIR}{item}.md'
    written = last(text)
    later = []
    for d in log.needs(item):
        path = f'{DIR}{d}.md'
        ended = log.status(d) == 'done' and written and last(path, '-Sstatus: done')
        if not ended:
            continue
        # The commit that converted the table wrote every file, so for those only the day is known.
        before = subprocess.run(['git', 'cat-file', '-e', f'{ended[0]}^:{path}'], capture_output=True).returncode == 0
        if ended[1] > written[1] if before else log.items[d].get('finished', '') > written[2]:
            later.append(f'- {d}: {log.items[d].get("title")}' + (f' (see `git show --stat {ended[0][:12]}`)' if before else ''))
    if not later:
        return ''
    return (f'{text}, which {item} is built from, was last changed before this was finished, and {item} depends on it:\n'
            + '\n'.join(later))


def on_hold(files, same):
    """New items that look like another one wait for the owner. Nothing is merged or dropped."""
    log = Backlog(files, set())
    for pair in same:
        i, other = pair.get('new'), pair.get('same_as')
        # It's Claude's answer, so only what fits counts.
        if i == other or not str(i).startswith('new-') or log.status(i) != 'open' or other not in log.items:
            continue
        path, h = f'{DIR}{i}.md', log.items[other]
        what = f'This looks the same as {other} ({h.get("title")}), which was {dict(open="added", done="finished").get(h.get("status"), "dropped")} in the meantime.'
        asked = log.items[i].get('needs_you')
        options = f'Drop this one; Build both; Add what is new here to {other}' if h.get('status') == 'open' else 'Drop this one; Build it anyway'
        files[path] = put(files[path], needs_you=f'{what} If it is, say so. {asked}' if asked else f'{what} What now? Options: {options}')
        log.items[i]['needs_you'] = what


def land(tree, main, mine, today, chat=False, same=()):
    files, there = from_git(tree, 'docs')
    if not on_files(there):
        return tree, []
    together(tree, main, mine)
    old, paths = from_git(main, 'docs')
    files = {p: t for p, t in files.items() if p.startswith((DIR, 'docs/plans/')) or p == TABLE}
    asked = dict(files)
    on_hold(asked, same)
    changes, notes = finish(asked, there, today, [p for p in files if p.startswith('docs/plans/') and old.get(p) != files[p]],
                            Backlog(old, paths), chat)
    changes = {**{p: t for p, t in asked.items() if files[p] != t}, **changes}
    return write_tree(tree, changes) if changes else tree, notes


def alone(what, rev, today):
    """main by itself: tidy it, or change the format."""
    files, there = from_git(rev, 'docs')
    if what == 'tidy':
        if not on_files(there):
            return rev
        files = {p: t for p, t in files.items() if p.startswith((DIR, 'docs/plans/')) or p == TABLE}
        changes, _ = finish(files, there, today, [p for p in files if p.startswith('docs/plans/')])
    elif what == 'convert':
        changes = convert(files, there)
    else:
        if not on_files(there):
            return rev
        changes = {p: None for p in there if p.startswith(DIR)}
        changes[TABLE] = Backlog(files, there).table(plain=True)
    return write_tree(rev, changes) if changes else rev


def convert(files, there):
    text, rows = split(files.get(TABLE, ''))
    made = {}
    odd = [r[0] for t, cells in (('open', 6), ('done', 4)) for r in rows[t] if len(r) != cells]
    if odd:
        raise Wrong(f'It can\'t be converted: {", ".join(odd)} has too many or too few cells.')
    for i, title, size, plan, feedback, needs in rows['open']:
        made[i] = dict(id=i, title=title, status='open', size=size, plan=plan, feedback=feedback, needs_you=needs)
    for i, title, plan, end in rows['done']:
        if i in made:
            raise Wrong(f'{i} is in the backlog twice.')
        date = re.search(r'\d{4}-\d\d-\d\d', end)
        made[i] = dict(id=i, title=title, plan=plan, finished=date[0] if date else '')
        made[i].update(dict(status='done') if end.startswith('✅') else dict(status='dropped', reason=re.sub(r'^✂\ufe0f?\s*', '', end) or '-'))
    new = {f'{DIR}{i}.md': put('---\n---\n', **h) for i, h in made.items()}
    new[ORDER] = ('# Your order\n\nWhat is listed here gets built first, from top to bottom. A script ranks the rest: fixes, then what\n'
                  'the most others wait for, then small before large. IDs only, and finished ones may stay.\n\n'
                  + ''.join(f'- {r[0]}\n' for r in rows['open']))
    everything, paths = {**files, **new}, there | set(new)
    log = Backlog(everything, paths)
    wrong = list(log.problems())
    if wrong:
        raise Wrong('It can\'t be converted like this:\n' + '\n'.join(f'- {w}' for w in wrong))
    new[TABLE] = everything[TABLE] = log.table()
    # The proof: the table written from the files says exactly what the old one said.
    after, back = split(new[TABLE])
    same = lambda r: sorted([[c.replace('✂ ', '✂️ ') for c in x] for x in r])
    lost = [x for t in rows for x in same(rows[t]) if x not in same(back[t])]
    if lost or [r[0] for r in rows['open']] != [r[0] for r in back['open']] or any(len(rows[t]) != len(back[t]) for t in rows) \
            or after.replace(NOTE + '\n', '').split() != text.split():
        raise Wrong(f'The converted backlog does not say the same as before, so nothing was changed. First difference: {lost[:1]}')
    return new


def main(args):
    today = os.environ.get('TODAY') or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    what, rest = (args or ['help'])[0], args[1:]
    if what == 'check':
        files, there = from_folder()
        wrong = list(Backlog(files, there).problems('--chat' in rest))
        # What only the script may write.
        base = subprocess.run(['git', 'merge-base', 'origin/main', 'HEAD'], capture_output=True, text=True).stdout.strip()
        if base:
            before, paths = from_git(base, 'docs/backlog', TABLE)
            if on_files(paths):
                if before.get(TABLE) != files.get(TABLE, '').replace('\r\n', '\n'):
                    wrong.append(f'{TABLE} is written by a script. Put it back with "git checkout {base[:12]} -- {TABLE}", and change the files in docs/backlog/')
                wrong += [f'{p} was deleted. An item stays: use status: dropped, with a reason' for p in before if p.startswith(DIR) and p not in files]
                wrong += [f'{p}: a script hands out numbers when it lands. Call it new-some-words.md, with that as its id'
                          for p in files if re.match(DIR + r'B-\d', p) and p not in before]
        for w in wrong:
            print(f'- {w}')
        return bool(wrong)
    if what == 'table':
        files, there = from_git(rest[0], 'docs/backlog', TABLE) if rest else from_folder()
        sys.stdout.write(Backlog(files, there).table() if on_files(there) else files.get(TABLE, ''))
        return 0
    if what == 'news':
        sys.stdout.write(news(*rest))
        return 0
    if what == 'reread':
        print(reread(*rest))
        return 0
    if what in ('held', 'land', 'tidy', 'convert', 'back'):
        try:
            if what == 'held':
                held(*rest)
            elif what == 'land':
                same = json.load(open(os.environ['SAME'])) if os.environ.get('SAME') else []
                tree, notes = land(*rest, today, bool(os.environ.get('CHAT')), same)
                if os.environ.get('NUMBERS'):
                    open(os.environ['NUMBERS'], 'w').write('\n'.join(notes))
                print(tree)
            else:
                print(alone(what, git('rev-parse', rest[0] + '^{tree}').decode().strip(), today))
            return 0
        except Wrong as why:
            print(why, file=sys.stderr)
            return why.code
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
