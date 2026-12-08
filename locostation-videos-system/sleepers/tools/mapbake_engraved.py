#!/usr/bin/env python3
"""Rasheed History · map texture bake: assets/land.json → assets/map_<view>_<ppd>.png for every map scene in edit.json.

    python -I tools/mapbake.py [--edit edit.json]

The engraved look is computed here once instead of in the page: charcoal land with a fine diagonal hatch and stipple, black sea,
paper water-lines at fixed distances from every coast (a true distance field, so the rings stay even), a faint 10° graticule and a
paper coastline. Same projection as engine/scenes/map.js: x = (lon − lon0)·cos(mid-lat)·ppd, y = (lat1 − lat)·ppd. No borders.
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEA, LAND, PAPER = np.array([17, 19, 22], np.float32), np.array([42, 45, 49], np.float32), np.array([232, 223, 202], np.float32)


def key(view, ppd): return 'map_' + '_'.join(str(v).replace('-', 'm').replace('.', 'p') for v in view) + f'_{ppd}'


def bake(view, ppd, land, out):
    lo0, lo1, la0, la1 = view; cz = math.cos(math.radians((la0 + la1) / 2)); SS = 2
    TW, TH = round((lo1 - lo0) * cz * ppd), round((la1 - la0) * ppd); w, h = TW * SS, TH * SS
    P = lambda lo, la: ((lo - lo0) * cz * ppd * SS, (la1 - la) * ppd * SS)
    m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    for r in land['rings']: d.polygon([P(x, y) for x, y in r], fill=255)
    for r in land.get('lakes', []): d.polygon([P(x, y) for x, y in r], fill=0)     # lakes read as water
    L = np.asarray(m) > 127
    dist_sea = ndimage.distance_transform_edt(~L) / SS          # px (output scale) from the coast, in the sea
    dist_land = ndimage.distance_transform_edt(L) / SS
    img = np.empty((h, w, 3), np.float32); img[:] = SEA
    # water-lines: N rings at spacing sp, each ~1.1 px wide, fading offshore
    N, sp = 7, ppd * .11
    for i in range(1, N + 1):
        a = .17 * (1 - (i - 1) / N); band = np.clip(1 - np.abs(dist_sea - i * sp) / .65, 0, 1) * (~L)
        img += (PAPER - img) * (band * a)[..., None]
    # graticule (dashed) every 10°
    yy, xx = np.mgrid[0:h, 0:w]
    for lo in range(math.ceil(lo0 / 10) * 10, int(lo1) + 1, 10):
        x = P(lo, 0)[0]; g = (np.abs(xx - x) < SS * .6) & ((yy // (9 * SS)) % 2 == 0); img[g] += (PAPER - img[g]) * .05
    for la in range(math.ceil(la0 / 10) * 10, int(la1) + 1, 10):
        y = P(0, la)[1]; g = (np.abs(yy - y) < SS * .6) & ((xx // (9 * SS)) % 2 == 0); img[g] += (PAPER - img[g]) * .05
    # land: charcoal, a fine engraved diagonal hatch, stipple
    img[L] = LAND
    hatch = ((xx + yy) % (7 * SS)) < SS * .9
    img[L & hatch] *= .82
    rng = np.random.default_rng(77); st = (rng.random((h, w)) < .006) & L; img[st] += (PAPER - img[st]) * .18
    # coastline: paper, ~1.4 px, on the land side
    coast = np.clip(1 - dist_land / 1.4, 0, 1) * L
    img += (PAPER - img) * (coast * .62)[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').resize((TW, TH), Image.LANCZOS)
    im.save(out, optimize=True); return TW, TH


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--edit', default=os.path.join(HERE, 'edit.json')); a = ap.parse_args()
    land = json.load(open(os.path.join(HERE, 'assets', 'land.json'), encoding='utf-8'))
    E = json.load(open(a.edit, encoding='utf-8')); done = set()
    for s in E['scenes']:
        if s['type'] != 'map': continue
        v, ppd = s['p']['view'], s['p'].get('ppd', 72); k = key(v, ppd)
        if k in done: continue
        out = os.path.join(HERE, 'assets', k + '.png'); TW, TH = bake(v, ppd, land, out); done.add(k)
        print(f'{k}.png  {TW}x{TH}')


if __name__ == '__main__':
    main()

