#!/usr/bin/env python3
"""Rasheed History · map land prep: Natural Earth land polygons (public domain) → assets/land.json for the map scene.

    python -I tools/landprep.py --src ../raw/map/ne_50m_land.geojson --bounds -80,10,38,64 [--tol 0.03] [--out assets/land.json]

Keeps only the rings whose bounding box meets the bounds (plus a margin), simplifies each ring (Douglas–Peucker, tolerance in degrees),
drops rings that collapse, and rounds to 3 decimals. Land only: the style draws no political borders (DIRECTOR.md §13).
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dp(pts, tol):
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** .5 or 1e-12
        best, bi = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]; d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / L if (dx or dy) else ((x - x1) ** 2 + (y - y1) ** 2) ** .5
            if d > best: best, bi = d, i
        if best > tol: keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--src', required=True); ap.add_argument('--bounds', required=True); ap.add_argument('--tol', type=float, default=.03); ap.add_argument('--lakes', default='', help='Natural Earth lakes geojson: lake rings are cut out of the land (min area --lake-min sq deg)'); ap.add_argument('--lake-min', type=float, default=.15)
    ap.add_argument('--out', default=os.path.join(HERE, 'assets', 'land.json')); a = ap.parse_args()
    lo0, lo1, la0, la1 = map(float, a.bounds.split(',')); m = 3
    G = json.load(open(a.src, encoding='utf-8')); rings = []
    for f in G['features']:
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in polys:
            for r in poly[:1]:     # outer rings only (lakes are not drawn)
                xs, ys = [p[0] for p in r], [p[1] for p in r]
                if max(xs) < lo0 - m or min(xs) > lo1 + m or max(ys) < la0 - m or min(ys) > la1 + m: continue
                s = dp([(round(x, 4), round(y, 4)) for x, y in r], a.tol)
                if len(s) >= 4: rings.append([[round(x, 3), round(y, 3)] for x, y in s])
    lakes = []
    if a.lakes:
        for f in json.load(open(a.lakes, encoding='utf-8'))['features']:
            g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            for poly in polys:
                r = poly[0]; xs, ys = [p[0] for p in r], [p[1] for p in r]
                if max(xs) < lo0 - m or min(xs) > lo1 + m or max(ys) < la0 - m or min(ys) > la1 + m: continue
                area = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]))) / 2
                if area < a.lake_min: continue
                s = dp([(round(x, 4), round(y, 4)) for x, y in r], a.tol)
                if len(s) >= 4: lakes.append([[round(x, 3), round(y, 3)] for x, y in s])
    out = {'bounds': [lo0, lo1, la0, la1], 'source': 'Natural Earth 1:50m land and lakes (public domain), naturalearthdata.com', 'rings': rings, 'lakes': lakes}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'land.json: {len(rings)} rings, {len(lakes)} lakes, {sum(len(r) for r in rings)} points → {a.out}')


if __name__ == '__main__':
    main()

