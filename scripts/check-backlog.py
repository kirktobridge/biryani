#!/usr/bin/env python3
"""Checks that docs/BACKLOG.md has the format every script here reads. Says what is wrong,
one thing per line, and fails. No Claude.  check-backlog.py [FILE, or - for what's piped in]

With one file per item (docs/backlog/ORDER.md exists), backlog.py checks those instead.

The format is in templates/docs/BACKLOG.md and the loop:backlog skill.
"""
import os, re, subprocess, sys

TABLES = {
    'Open': ['ID', 'Title', 'Size', 'Plan', 'Feedback', 'Needs you'],
    'Done': ['ID', 'Title', 'Plan', 'Done'],
}


def problems(text):
    table, headers, ids = None, {}, {}
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith('## '):
            table = line[3:].strip()
            if table in TABLES:
                if table in headers:
                    yield f'line {n}: "## {table}" is there twice'
                headers.setdefault(table, None)
            continue
        if not line.lstrip().startswith('|'):
            if re.match(r'\s*B-\d+\s*\|', line):
                yield f'line {n}: a row must start with "|"'
            continue
        cells = [c.strip() for c in line.strip().removesuffix('|').split('|')[1:]]
        row = bool(cells and re.match(r'B-\d+', cells[0]))
        if table not in TABLES:
            if row:
                yield f'line {n}: {cells[0]} is outside the "## Open" and "## Done" tables'
            continue
        want = TABLES[table]
        if not row:
            if re.fullmatch(r'[\s:|-]+', line):
                continue
            if cells == want and headers[table] is None:
                headers[table] = n
            else:
                yield f'line {n}: not a row, and not the header of {table}: {" | ".join(want)}'
            continue
        i = cells[0]
        if not re.fullmatch(r'B-\d{2,}', i):
            yield f'line {n}: "{i}" is not an ID like B-07'
        if i in ids:
            yield f'line {n}: {i} is already on line {ids[i]}'
        ids.setdefault(i, n)
        if headers[table] is None:
            yield f'line {n}: {i} comes before the header of {table}'
        if len(cells) != len(want) or not line.rstrip().endswith('|'):
            yield f'line {n}: {i} has {len(cells)} cells instead of {len(want)}. A cell can\'t contain "|"'
            continue
        if not cells[1]:
            yield f'line {n}: {i} has no title'
        if table == 'Open':
            if cells[2] not in ('S', 'M', 'L'):
                yield f'line {n}: {i} needs S, M or L as its size, not "{cells[2]}"'
            if cells[4] not in ('', 'ask'):
                yield f'line {n}: Feedback of {i} is "ask" or empty, not "{cells[4]}"'
        elif not re.match(r'✅ \d{4}-\d\d-\d\d$|✂', cells[3]):
            yield f'line {n}: {i} is done, so it needs "✅ YYYY-MM-DD", or "✂️" and a reason'
    for table in TABLES:
        if table not in headers:
            yield f'there is no "## {table}" heading'
        elif headers[table] is None:
            yield f'{table} has no header: {" | ".join(TABLES[table])}'


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else 'docs/BACKLOG.md'
    if len(sys.argv) == 1 and os.path.exists('docs/backlog/ORDER.md'):
        sys.exit(subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backlog.py'), 'check']).returncode)
    try:
        text = (sys.stdin if path == '-' else open(path, encoding='utf-8')).read()
    except FileNotFoundError:
        sys.exit(print(f'- {path} is missing') or 1)
    found = list(problems(text))
    for problem in found:
        print(f'- docs/BACKLOG.md, {problem}')
    sys.exit(1 if found else 0)
