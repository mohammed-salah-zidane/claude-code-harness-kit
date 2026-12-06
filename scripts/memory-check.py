#!/usr/bin/env python3
"""Check a Claude Code auto-memory folder: what the index costs, and what has drifted.

Run: python3 memory-check.py [memory folder]
Without an argument it checks the memory folder of the project in the current directory.
It reads only; it changes nothing.

Reports the index size, index lines over 150 characters, notes that neither the index nor an
archive index lists, index links to files that do not exist, and how many [[links]] name no note.
"""
import glob, os, re, sys

LONG = 150

if len(sys.argv) > 1:
    folder = os.path.expanduser(sys.argv[1])
else:
    slug = re.sub(r'[^A-Za-z0-9]', '-', os.getcwd())
    folder = os.path.expanduser(f'~/.claude/projects/{slug}/memory')
index = os.path.join(folder, 'MEMORY.md')
if not os.path.isfile(index):
    sys.exit(f'No MEMORY.md in {folder}. Pass the memory folder as the first argument.')

indexes = [index] + sorted(p for p in glob.glob(os.path.join(folder, '*.md')) if 'archive' in os.path.basename(p).lower())
notes = sorted(p for p in glob.glob(os.path.join(folder, '*.md'))
               if p not in indexes and not os.path.basename(p).startswith('MEMORY'))

text = open(index, encoding='utf-8', errors='ignore').read()
lines = text.splitlines()
long_lines = [l for l in lines if len(l) > LONG and not l.startswith('#')]
print(f'folder         {folder}')
print(f'index          {len(text.encode()):,} bytes, {len(lines)} lines, {len(long_lines)} over {LONG} characters')
for p in indexes[1:]:
    print(f'archive        {os.path.basename(p)}: {os.path.getsize(p):,} bytes (read by search, not loaded)')
print(f'notes          {len(notes)}')

listed, missing = set(), []
for p in indexes:
    for target in re.findall(r'\]\(([^)#\s]+\.md)\)', open(p, encoding='utf-8', errors='ignore').read()):
        name = os.path.basename(target)
        listed.add(name)
        if p == index and not os.path.isfile(os.path.join(folder, name)):
            missing.append(name)
unlisted = [os.path.basename(p) for p in notes if os.path.basename(p) not in listed]
print(f'not listed     {len(unlisted)} notes that no index links to')
for n in unlisted[:15]:
    print(f'                 {n}')
if len(unlisted) > 15:
    print(f'                 … and {len(unlisted) - 15} more')
print(f'dead links     {len(missing)} index links to files that do not exist')
for n in missing[:15]:
    print(f'                 {n}')

names = set()
for p in notes:
    names.add(os.path.splitext(os.path.basename(p))[0].lower())
    m = re.search(r'^name:\s*(.+)$', open(p, encoding='utf-8', errors='ignore').read(2000), re.M)
    if m:
        names.add(m.group(1).strip().strip('"\'').lower())
open_links = 0
for p in notes:
    for name in re.findall(r'\[\[([^\]]+)\]\]', open(p, encoding='utf-8', errors='ignore').read()):
        if name.strip().lower() not in names:
            open_links += 1
print(f'open [[links]] {open_links} name no note (allowed: they mark notes worth writing)')
if long_lines:
    print(f'\nLongest index lines ({min(5, len(long_lines))} of {len(long_lines)}):')
    for l in sorted(long_lines, key=len, reverse=True)[:5]:
        print(f'  {len(l):4}  {l[:100]}…')
