#!/usr/bin/env python3
"""Merges docs/BACKLOG.md item by item instead of line by line. No Claude.

Git calls it a conflict when two changes touch neighboring rows, even if they have
nothing to do with each other. Here every row is known by its ID, so only one thing is
a real conflict: both sides changed the same item, or the order, in different ways.

Git runs this as a merge driver (see backlog-git.sh):  merge-backlog.py BASE OURS THEIRS
It writes the result to OURS. On a real conflict it leaves git's usual markers there and
exits with 1.  A backlog that breaks the format
(check-backlog.py) counts as a conflict too: guessing could lose or double an item.
"""
import re, subprocess, sys

ROW = re.compile(r'\|\s*(B-\d+)\s*\|')
NAMES = {'## Open': 'open', '## Done': 'done'}


class Conflict(Exception):
    pass


def parse(text):
    """The text without its rows, and per table the rows in order: [(id, line)]"""
    rest, rows, table = [], {'open': [], 'done': []}, None
    ended = set()
    for line in text.splitlines(keepends=True):
        if line.startswith('## '):
            table = NAMES.get(line.strip())
        found = ROW.match(line)
        if not found:
            if table and rows[table] and rest[-1] == f'\0{table}\n':
                ended.add(table)
            rest.append(line)
            # Where rows go if there are none: right under the header.
            if table and re.match(r'\|[\s:|-]+\|\s*$', line) and f'\0{table}\n' not in rest:
                rest.append(f'\0{table}\n')
            continue
        if not table or table in ended:
            raise Conflict('a row outside the two tables')
        if f'\0{table}\n' not in rest:
            rest.append(f'\0{table}\n')
        rows[table].append((found[1], line if line.endswith('\n') else line + '\n'))
    if any(rest.count(f'\0{t}\n') != 1 for t in rows):
        raise Conflict('a table is missing')
    ids = [i for t in rows.values() for i, _ in t]
    if len(ids) != len(set(ids)):
        raise Conflict('an ID is used twice')
    return ''.join(rest), rows


def items(rows):
    return {i: (table, line) for table in rows for i, line in rows[table]}


def pick(what, base, ours, theirs):
    if ours == theirs or theirs == base:
        return ours
    if ours == base:
        return theirs
    raise Conflict(f'{what} changed on both sides')


def order(table, base, ours, theirs, final):
    """One side's order, with what only the other side has put behind its neighbor there."""
    b, o, t = ([i for i, _ in side[table]] for side in (base, ours, theirs))
    moved = lambda side: [i for i in side if i in b] != [i for i in b if i in side]
    if moved(o) and moved(t) and [i for i in o if i in t] != [i for i in t if i in o]:
        raise Conflict('the order changed on both sides')
    lead, other = (o, t) if moved(o) else (t, o)
    wanted = {i for i, (where, _) in final.items() if where == table}
    result = [i for i in lead if i in wanted]
    for n, i in enumerate(other):
        if i in wanted and i not in result:
            before = next((x for x in reversed(other[:n]) if x in result), None)
            result.insert(result.index(before) + 1 if before else 0, i)
    return result


def text_merge(paths):
    """git's own merge of three files: (result, whether it's clean)"""
    done = subprocess.run(['git', 'merge-file', '-p', '-L', 'ours', '-L', 'base', '-L', 'theirs',
                           paths[1], paths[0], paths[2]], capture_output=True)
    return done.stdout.decode(), done.returncode == 0


def merge(base, ours, theirs, scratch):
    (base_text, base), (our_text, ours), (their_text, theirs) = map(parse, (base, ours, theirs))
    paths = []
    for name, text in (('base', base_text), ('ours', our_text), ('theirs', their_text)):
        paths.append(f'{scratch}/{name}')
        with open(paths[-1], 'w', newline='') as f:
            f.write(text.replace('\0', '\1'))  # a file with \0 counts as binary
    text, clean = text_merge(paths)
    if not clean:
        raise Conflict('the text around the tables changed on both sides')
    text = text.replace('\1', '\0')
    b, o, t = map(items, (base, ours, theirs))
    final = {i: pick(i, b.get(i), o.get(i), t.get(i)) for i in {**b, **o, **t}}
    final = {i: kept for i, kept in final.items() if kept}
    for table in NAMES.values():
        rows = ''.join(final[i][1] for i in order(table, base, ours, theirs, final))
        text = text.replace(f'\0{table}\n', rows)
    if sorted(items(parse(text)[1]).items()) != sorted(final.items()):
        raise Conflict('the result does not add up')
    return text


def main():
    import tempfile
    paths = sys.argv[1:4]
    read = lambda p: open(p, encoding='utf-8', newline='').read()
    try:
        with tempfile.TemporaryDirectory() as scratch:
            result, code = merge(*map(read, paths), scratch), 0
    except (Conflict, UnicodeDecodeError) as why:
        # Also when git itself sees none: the same new ID in two places, for instance.
        print(f'docs/BACKLOG.md: {why}', file=sys.stderr)
        result, code = text_merge(paths)[0], 1
    with open(paths[1], 'w', encoding='utf-8', newline='') as f:
        f.write(result)
    return code


if __name__ == '__main__':
    sys.exit(main())
