#!/usr/bin/env python3
"""Rasheed History · OpenStreetMap extract (ODbL; credit "© OpenStreetMap contributors" in the description) for street-level maps.

    python -I tools/osm.py englewood 41.760 -87.672 41.798 -87.610            # streets, rail, parks  → $RH_DATA/osm/englewood.json
    python -I tools/osm.py sacramento 38.25 -122.05 39.05 -120.75 --metro     # metro scale: rivers, main roads, place names

Then in the map scene: atlas: {streets: 'osm/englewood.json'} (street level) or atlas: {osm: 'osm/sacramento.json'} (metro).
Overpass servers are often busy: this retries over several mirrors.
"""
import argparse, os, sys, time, urllib.parse, urllib.request

DATA = os.environ.get('RH_DATA', os.path.join(os.path.expanduser('~'), 'rasheed-history-data'))
MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
           'https://overpass.private.coffee/api/interpreter']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('s', type=float); ap.add_argument('w', type=float); ap.add_argument('n', type=float); ap.add_argument('e', type=float)
    ap.add_argument('--metro', action='store_true'); a = ap.parse_args(); bb = f'{a.s},{a.w},{a.n},{a.e}'
    if a.metro: body = f'way["highway"~"^(motorway|trunk|primary)$"]({bb});way["waterway"="river"]({bb});node["place"~"^(city|town|suburb)$"]({bb});'
    else: body = f'way["highway"]({bb});way["railway"]({bb});way["leisure"="park"]({bb});'
    q = f'[out:json][timeout:180];({body});out geom;'
    out = os.path.join(DATA, 'osm', a.name + '.json'); os.makedirs(os.path.dirname(out), exist_ok=True)
    for i in range(12):
        url = MIRRORS[i % len(MIRRORS)]
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'RasheedHistory/1.0'}), timeout=240).read()
            if not b.lstrip().startswith(b'{'): raise RuntimeError('not JSON: ' + b[:80].decode('utf-8', 'replace'))
            open(out, 'wb').write(b); print(f'{out}  {len(b) / 1e6:.1f} MB'); return
        except Exception as e: print(f'{url}: {str(e)[:100]} — retrying', file=sys.stderr); time.sleep(10 + 5 * i)
    sys.exit('Overpass is unavailable right now; try again later')


if __name__ == '__main__':
    main()
