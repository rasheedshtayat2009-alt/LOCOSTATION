#!/usr/bin/env python3
"""Rasheed History · fact coverage check: FACTS.md ↔ narration (audio/lines.json) ↔ on-screen text (edit.json).

    python -I tools/factcheck.py

Fails (exit 1) when
  · a narration line id has no FACTS row listing it under "Appears"
  · a scene that puts factual text on screen has no FACTS row listing it
  · a number shown on screen in a scene (a year, a day, a time) is absent from every FACTS row that lists that scene
  · a row's status is UNVERIFIED, empty, or outside the vocabulary
It does not judge truth; it guarantees that nothing reaches the screen or the voice without a row someone has sourced.
"""
import json, os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = ('VERIFIED', 'ATTRIBUTED', 'REPORTED', 'RECONSTRUCTION', 'INTERPRETATION')
KEYS = {'text', 'title', 'sub', 'label', 'name', 'role', 'head', 'src', 'line', 'slug', 'basis', 'caption'}
NONFACT = {'chip', 'wordmark'}   # category chips and branding


def rows():
    out = []
    for l in open(os.path.join(D, 'FACTS.md'), encoding='utf-8'):
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if len(c) == 5 and re.match(r'^F\d+$', c[0]): out.append({'id': c[0], 'claim': c[1], 'status': c[2], 'src': c[3], 'appears': {a.strip() for a in c[4].split(',')}})
    return out


def texts(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in KEYS and isinstance(v, str) and v and not v.startswith('@'): out.append(v)
            elif k not in NONFACT: texts(v, out)
    elif isinstance(o, list):
        for v in o: texts(v, out)
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    R = rows(); bad = []
    if not R: print('FAIL no rows parsed from FACTS.md'); sys.exit(1)
    for r in R:
        if not r['status'].startswith(STATUS) or 'UNVERIFIED' in r['status'].upper(): bad.append(f'{r["id"]}: status {r["status"]!r}')
    lines = json.load(open(os.path.join(D, 'audio', 'lines.json'), encoding='utf-8'))
    lines = lines['lines'] if isinstance(lines, dict) else lines
    for l in lines:
        if not any(l['id'] in r['appears'] for r in R): bad.append(f'narration {l["id"]} has no FACTS row: {l["text"][:60]}…')
    E = json.load(open(os.path.join(D, 'edit.json'), encoding='utf-8'))
    MON = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
    for s in E['scenes']:
        T = [t for t in texts(s['p'], []) if re.search(r'[A-Za-z0-9]', t)]
        if not T: continue
        mine = [r for r in R if s['id'] in r['appears']]
        if not mine: bad.append(f'scene {s["id"]} shows text but no FACTS row lists it: {T[:3]}'); continue
        corpus = ' '.join(r['claim'] + ' ' + r['src'] for r in mine)
        for t in T:
            for n in re.findall(r'\d+(?:[.:]\d+)?', t):
                if n not in corpus and n.replace(':', '.') not in corpus: bad.append(f'scene {s["id"]}: "{n}" in "{t}" is in no FACTS row for this scene')
        # dates given as data (timeline events): yyyy-mm-dd must match a row's day and year
        for ev in s['p'].get('events', []) or []:
            if isinstance(ev, dict) and re.match(r'^\d{4}-\d\d-\d\d$', str(ev.get('date', ''))):
                y, m, d = ev['date'].split('-')
                if not any(y in r['claim'] and re.search(rf'\b{int(d)}\b', r['claim']) for r in mine): bad.append(f'scene {s["id"]}: event date {ev["date"]} not in its rows')
    for b in bad: print('FAIL', b)
    print(f'facts: {len(R)} rows · {len(lines)} narration lines · {"OK" if not bad else str(len(bad)) + " failures"}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
