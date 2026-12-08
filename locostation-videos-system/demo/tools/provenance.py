#!/usr/bin/env python3
"""Rasheed History · per-shot provenance table: film.json + assets.json + SOURCES.jsonl → out/shots.md

    python -I tools/provenance.py

One row per scene: time in → out, scene type, every picture on screen (asset id, status, its on-screen tag) and the record it
comes from. Scenes with no picture are listed as drawn (typography, chapter cards, maps, compare sheets, reconstructions).
Story-neutral: it reads whatever film the folder holds.
"""
import json, os, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIC = ('photo', 'doc', 'id')
DRAWN = {'chapter': 'Chapter card (type only)', 'typography': 'Typography (type only)', 'map': 'Map: Natural Earth coastlines, engraved for the film; routes approximate',
         'compare': 'Comparison sheet (type only): claims vs record', 'reconstruction': 'RECONSTRUCTION: schematic drawn for the film from the written record',
         'timeline': 'Timeline (type only)', 'connections': 'Evidence board'}


def pics(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in PIC and isinstance(v, str): out.append(v)
            else: pics(v, out)
    elif isinstance(o, list):
        for v in o: pics(v, out)
    return out


def mmss(t): return f'{int(t // 60)}:{t % 60:04.1f}'


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    F = json.load(open(os.path.join(D, 'film.json'), encoding='utf-8'))
    A = {k: v for k, v in json.load(open(os.path.join(D, 'assets.json'), encoding='utf-8')).items() if not k.startswith('_')}
    R = [json.loads(l) for l in open(os.path.join(D, 'SOURCES.jsonl'), encoding='utf-8') if l.strip()]
    rec = lambda src: max((r for r in R if src.startswith(r['input'])), key=lambda r: len(r['input']), default=None)
    rows = ['| # | Time | Scene | Type | On screen | Status | Record |', '|---|---|---|---|---|---|---|']
    for i, s in enumerate(F['scenes'], 1):
        ids = [x for x in dict.fromkeys(pics(s.get('p', {}), [])) if x in A]
        if not ids:
            rows.append(f"| {i} | {mmss(s['t0'])}–{mmss(s['t1'])} | {s['id']} | {s['type']} | {DRAWN.get(s['type'], 'Drawn for the film')} | "
                        f"{'reconstruction' if s['type'] in ('map', 'reconstruction') else 'graphic'} | {'naturalearth' if s['type'] == 'map' else '—'} |")
            continue
        for j, k in enumerate(ids):
            a = A[k]; r = rec(a.get('source', '')); pre = f"| {i} | {mmss(s['t0'])}–{mmss(s['t1'])} | {s['id']} | {s['type']} |" if j == 0 else '| | | | |'
            rows.append(f"{pre} {a.get('tag', k)} | {a.get('status', '?')} | {r['name'] if r else '?'} |")
    os.makedirs(os.path.join(D, 'out'), exist_ok=True)
    open(os.path.join(D, 'out', 'shots.md'), 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    st = {}
    for s in F['scenes']:
        for k in dict.fromkeys(pics(s.get('p', {}), [])):
            if k in A: st[A[k]['status']] = st.get(A[k]['status'], 0) + 1
    print(f"shots.md: {len(F['scenes'])} scenes · picture uses by status {st}")


if __name__ == '__main__':
    main()
