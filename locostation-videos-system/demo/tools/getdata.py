#!/usr/bin/env python3
"""Rasheed History · map data: Natural Earth 1:10m (public domain) into ~/rasheed-history-data/ne (or $RH_DATA/ne). About 90 MB to
download, 450 MB unpacked; run once per computer. Street-level scenes add OpenStreetMap extracts with tools/osm.py.

    python -I tools/getdata.py            # only what is missing
"""
import io, os, sys, urllib.request, zipfile

DATA = os.environ.get('RH_DATA', os.path.join(os.path.expanduser('~'), 'rasheed-history-data')); NE = os.path.join(DATA, 'ne')
BASE = 'https://naciscdn.org/naturalearth/10m/'
FILES = {'cultural': ['ne_10m_admin_0_countries', 'ne_10m_admin_0_boundary_lines_land', 'ne_10m_admin_1_states_provinces', 'ne_10m_admin_1_states_provinces_lines',
                      'ne_10m_populated_places_simple', 'ne_10m_roads'],
         'physical': ['ne_10m_land', 'ne_10m_lakes', 'ne_10m_lakes_north_america', 'ne_10m_rivers_lake_centerlines', 'ne_10m_rivers_north_america'],
         'raster': ['SR_HR']}


def main():
    os.makedirs(NE, exist_ok=True)
    for kind, names in FILES.items():
        for n in names:
            if os.path.exists(os.path.join(NE, n + ('.tif' if kind == 'raster' else '.shp'))): print('have', n); continue
            url = f'{BASE}{kind}/{n}.zip'; print('get ', url, flush=True)
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'RasheedHistory/1.0'}), timeout=600).read()
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for m in z.namelist():
                    if m.endswith('/'): continue
                    open(os.path.join(NE, os.path.basename(m)), 'wb').write(z.read(m))
    print('map data ready in', NE)


if __name__ == '__main__':
    sys.exit(main())
