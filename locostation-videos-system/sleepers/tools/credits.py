#!/usr/bin/env python3
"""Rasheed History · credits for the video description (never on screen): SOURCES.jsonl (+ assets.json statuses) → out/description_sources.txt

    python -I tools/credits.py            # run in the film folder

One line per source, grouped: archive film, photographs and documents, newspapers, maps and data. Each line: what it is, its date,
who made or holds it, and the page. Anything marked reconstruction / illustration is listed as made for the film, with what it was built from.
"""
import json, os, sys
from collections import defaultdict

D = os.getcwd()


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    S = [json.loads(l) for l in open(os.path.join(D, 'SOURCES.jsonl'), encoding='utf-8') if l.strip()] if os.path.exists(os.path.join(D, 'SOURCES.jsonl')) else []
    A = json.load(open(os.path.join(D, 'assets.json'), encoding='utf-8')) if os.path.exists(os.path.join(D, 'assets.json')) else {}
    G = defaultdict(list)
    for r in S:
        f = (r.get('file') or '').lower(); kind = 'Archive film' if r.get('dur') or f.endswith(('.mp4', '.mpeg', '.mpg', '.webm', '.ogv', '.mov', '.mkv')) else \
            'Newspapers' if 'chroniclingamerica' in (r.get('page') or '') or 'newspaper' in (r.get('title') or '').lower() else 'Photographs and documents'
        bits = [r.get('title') or r.get('name'), r.get('date'), r.get('credit'), r.get('license'), r.get('page') or r.get('url')]
        G[kind].append(' — '.join(str(b).strip() for b in bits if b and str(b).strip()))
    G['Maps and data'] += ['Natural Earth (naturalearthdata.com), public domain — coastlines, borders, rivers, places, relief']
    if any('osm' in json.dumps(v) for v in A.values()) or os.path.isdir(os.path.join(D, 'assets')) and any(n.startswith('atlas_') for n in os.listdir(os.path.join(D, 'assets'))):
        G['Maps and data'].append('Street data © OpenStreetMap contributors (openstreetmap.org/copyright), where street maps appear')
    made = [f'{k}: {v.get("tag") or v.get("basis") or ""}'.strip() for k, v in A.items() if isinstance(v, dict) and v.get('status') in ('reconstruction', 'illustrative')]
    if made: G['Made for this film (labelled on screen)'] = made
    out = ['SOURCES', '']
    for k in ['Archive film', 'Photographs and documents', 'Newspapers', 'Maps and data', 'Made for this film (labelled on screen)']:
        if G.get(k): out += [k.upper()] + [f'• {x}' for x in dict.fromkeys(G[k])] + ['']
    os.makedirs(os.path.join(D, 'out'), exist_ok=True); p = os.path.join(D, 'out', 'description_sources.txt')
    open(p, 'w', encoding='utf-8').write('\n'.join(out)); print(f'{p}: {sum(len(v) for v in G.values())} lines')


if __name__ == '__main__':
    main()
