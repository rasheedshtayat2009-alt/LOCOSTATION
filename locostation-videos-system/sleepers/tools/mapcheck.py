#!/usr/bin/env python3
"""Rasheed History · map place check: every story place in an atlas map against real data, before render.

    python -I tools/mapcheck.py [--film film.json]

For each place: is it inside the map's view; is there a Natural Earth populated place of that name, and how far is it from the given
coordinates (> 15 km is flagged); for street-level maps, how far is the marker from the nearest OpenStreetMap street.
Highlights must exist in Natural Earth (mapbake stops otherwise). Exit 1 when anything is flagged.
"""
import argparse, json, math, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp import read

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NE = os.path.join(HERE, '..', 'data', 'ne')


def km(a, b):
    p1, p2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0] - a[0])
    return 6371 * math.acos(min(1, math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)))


def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--film', default=os.path.join(HERE, 'film.json')); a = ap.parse_args()
    F = json.load(open(a.film, encoding='utf-8')); places = {}
    for (k, (x, y)), at in read(os.path.join(NE, 'ne_10m_populated_places_simple')):
        for n in {at['name'], at.get('nameascii') or '', at.get('namealt') or ''}:
            if n: places.setdefault(norm(n), []).append((x, y, at.get('adm1name'), at.get('adm0name')))
    bad = 0
    for sc in F['scenes']:
        p = sc['p']
        if sc['type'] != 'map' or p.get('look') != 'atlas': continue
        lo0, lo1, la0, la1 = p['view']; street = p.get('atlas', {}).get('streets')
        G = json.load(open(os.path.join(HERE, '..', 'data', street), encoding='utf-8'))['elements'] if street else None
        for pl in p.get('places', []) + [{'name': 'ring: ' + (r.get('label') or ''), 'at': r['at']} for r in p.get('rings', [])]:
            x, y = pl['at']; msg = []
            if not (lo0 <= x <= lo1 and la0 <= y <= la1): msg.append('OUTSIDE VIEW'); bad += 1
            key = norm(pl['name'].replace(' ghetto', ''))
            if key in places:
                d = min(km((x, y), (q[0], q[1])) for q in places[key]); q = min(places[key], key=lambda q: km((x, y), (q[0], q[1])))
                msg.append(f'Natural Earth "{pl["name"]}" ({q[2]}, {q[3]}) {d:.1f} km away'); bad += d > 15
                if d > 15: msg.append('CHECK')
            elif not pl['name'].startswith('ring'): msg.append('not in Natural Earth places: verify from a gazetteer')
            if G:
                best = min(km((x, y), (n['lon'], n['lat'])) for e in G if e.get('tags', {}).get('highway') and e.get('geometry') for n in e['geometry'])
                msg.append(f'{best * 1000:.0f} m from the nearest OSM street node')
            print(f"{sc['id']:11s} {pl['name']:24s} {y:.4f}, {x:.4f}  " + '; '.join(msg))
    print('flags:', bad); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
