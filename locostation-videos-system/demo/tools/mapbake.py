#!/usr/bin/env python3
"""Rasheed History · atlas map bake: real geographic data → one texture + one label sheet per map scene.

    python -I tools/mapbake.py [--film film.json] [--only <scene id>]

For every scene with type "map" and p.look == "atlas" this writes
    assets/atlas_<id>.png    the map itself, drawn once (same projection as engine/scenes/map.js:
                             x = (lon − lon0)·cos(mid-lat)·ppd, y = (lat1 − lat)·ppd)
    assets/atlas_<id>.json   reference labels (countries, states, cities, lakes, streets) for the page to place upright and sharp,
                             outlines of highlighted states or countries, and the map's honesty note ("MODERN BORDERS" …)

Data (all real, nothing drawn by hand):
    Natural Earth 1:10m (public domain): land, lakes, rivers, countries, states/provinces, boundary lines, populated places, roads,
    and the SR_HR shaded relief raster;  OpenStreetMap (ODbL) for street-level scenes (p.atlas.streets = path of an Overpass JSON).

Look (the Rasheed History signature on a real map): warm paper land with soft shaded relief, muted grey-blue water with a few
engraved water-lines along every coast, ink borders, a paper-fibre texture over everything. Red is kept for the story (marker,
route, highlight), which the page draws on top.
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shp import read, signed_area

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get('RH_DATA', os.path.join(os.path.expanduser('~'), 'rasheed-history-data'))     # tools/getdata.py fills it
NE = os.environ.get('NE_DIR', os.path.join(DATA, 'ne'))
Image.MAX_IMAGE_PIXELS = None
W_SCREEN = 1920
MAXDIM = 6400

C = dict(water=(170, 188, 194), water_deep=(152, 172, 180), wline=(108, 134, 144), land=(233, 225, 205), land_far=(221, 213, 194),
         coast=(96, 112, 118), river=(116, 146, 158), border0=(92, 80, 66), border1=(132, 120, 104), road_case=(150, 136, 112),
         road=(246, 232, 190), road2=(178, 164, 140), street=(252, 248, 238), street_case=(176, 163, 140), rail=(74, 70, 64),
         park=(205, 212, 178), grat=(120, 112, 98), paper=(244, 238, 224))

# Border stability for the honesty note. US states / Canadian provinces: the year their present outline was fixed.
ADM1_SINCE = {'Oklahoma': 1907, 'Arizona': 1912, 'New Mexico': 1912, 'West Virginia': 1863, 'North Dakota': 1889, 'South Dakota': 1889,
              'Montana': 1889, 'Washington': 1889, 'Idaho': 1890, 'Wyoming': 1890, 'Utah': 1896, 'Nevada': 1866, 'Colorado': 1876,
              'Nebraska': 1867, 'Kansas': 1861, 'Minnesota': 1858, 'Oregon': 1859, 'California': 1850, 'Alaska': 1959, 'Hawaii': 1959,
              'Ontario': 1912, 'Québec': 1927, 'Newfoundland and Labrador': 1949, 'Manitoba': 1912, 'Saskatchewan': 1905, 'Alberta': 1905,
              'British Columbia': 1903, 'Nunavut': 1999, 'Northwest Territories': 1999, 'Yukon': 1898}
ADM1_DEFAULT = {'USA': 1850, 'CAN': 1873}


def sr(at, d):
    v = at.get('scalerank'); return d if v is None else v


def P_of(view, ppd):
    lo0, lo1, la0, la1 = view; cz = math.cos(math.radians((la0 + la1) / 2))
    TW, TH = round((lo1 - lo0) * cz * ppd), round((la1 - la0) * ppd)
    return cz, TW, TH, (lambda a: np.column_stack(((a[:, 0] - lo0) * cz * ppd, (la1 - a[:, 1]) * ppd)))


class Canvas:
    """uint8 compositing at 1×; vector layers rasterised at SS× into an L mask and box-filtered down (anti-aliasing)."""
    SS = 2

    def __init__(s, TW, TH, P): s.TW, s.TH, s.P = TW, TH, P; s.img = Image.new('RGB', (TW, TH), C['water'])

    def mask(s): m = Image.new('L', (s.TW * s.SS, s.TH * s.SS), 0); return m, ImageDraw.Draw(m)

    def down(s, m): return m.resize((s.TW, s.TH), Image.BOX)

    def put(s, m, col, a=1.0, ss=True):
        if ss: m = s.down(m)
        if a < 1: m = m.point(lambda v: int(v * a))
        s.img = Image.composite(Image.new('RGB', (s.TW, s.TH), col), s.img, m)

    def px(s, ring): return [tuple(q) for q in (s.P(ring) * s.SS).tolist()]


def polys(d, rings, fill=255):
    """even-odd by orientation: shapefile outer rings are clockwise (negative signed area in lon/lat), holes counter-clockwise."""
    for r, pts in rings:
        if len(pts) >= 3: d.polygon(pts, fill=fill if signed_area(r) <= 0 else 0)


def dashed(pts, pat):
    out, on, i, rem = [], [], 0, pat[0]; cur = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); pos = 0
        while L - pos > rem:
            pos += rem; f = pos / L; q = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f); cur.append(q)
            if i % 2 == 0 and len(cur) > 1: out.append(cur)
            i += 1; rem = pat[i % len(pat)]; cur = [q]
        rem -= L - pos; cur.append(b)
    if i % 2 == 0 and len(cur) > 1: out.append(cur)
    return out


def lines(d, seq, w, dash=None):
    for pts in seq:
        if len(pts) < 2: continue
        for part in (dashed(pts, dash) if dash else [pts]):
            d.line(part, fill=255, width=max(1, round(w)), joint='curve')


def thin(r, tol):
    """drop vertices closer than tol (degrees) to the last kept one: enough for outlines the page draws over the map"""
    keep = [r[0]]
    for q in r[1:]:
        if abs(q[0] - keep[-1][0]) + abs(q[1] - keep[-1][1]) >= tol: keep.append(q)
    keep.append(r[-1]); return [[round(float(x), 5), round(float(y), 5)] for x, y in keep]


def relief(view, TW, TH):
    """SR_HR (1 arc-minute, flat ≈ 203) cropped to the view and resampled to the texture; returns a multiply layer"""
    lo0, lo1, la0, la1 = view; im = Image.open(os.path.join(NE, 'SR_HR.tif'))
    x0, x1 = (lo0 + 180) * 60 - .5, (lo1 + 180) * 60 - .5; y0, y1 = (90 - la1) * 60 - .5, (90 - la0) * 60 - .5
    pad = 2; box = (max(0, int(x0) - pad), max(0, int(y0) - pad), min(im.width, int(x1) + pad + 1), min(im.height, int(y1) + pad + 1))
    cr = im.crop(box); fx0, fy0 = x0 - box[0], y0 - box[1]
    sub = cr.transform((TW, TH), Image.EXTENT, (fx0, fy0, fx0 + (x1 - x0), fy0 + (y1 - y0)), Image.BICUBIC)
    a = np.asarray(sub, np.float32) / 203.0
    return a


def paper(TW, TH, seed=7):
    """paper-fibre multiply: soft mottling + fine fibres, about ±3 %"""
    g = np.random.default_rng(seed)
    cell = max(TW, TH) / 9; lo = Image.fromarray((g.random((max(2, round(TH / cell)), max(2, round(TW / cell)))) * 255).astype(np.uint8)).resize((TW, TH), Image.BICUBIC)
    lo = np.asarray(lo, np.float32) / 255 - .5
    fib = ndimage.gaussian_filter(g.random((TH, TW)).astype(np.float32), (.6, 2.2)) - .5
    return 1 + lo * .035 + fib * .07


def bake(sc, out_png, out_json):
    p = sc['p']; A = p.get('atlas', {}); view = p['view']; ppd = p['ppd']; lo0, lo1, la0, la1 = view
    cz, TW, TH, P = P_of(view, ppd); cv = Canvas(TW, TH, P); bb = (lo0 - .5, la0 - .5, lo1 + .5, la1 + .5)
    span = p.get('span', lo1 - lo0); km_per_px = 111.32 / ppd                    # rough, for choosing detail
    focus = set(A.get('focus', []))                                              # adm0_a3 codes drawn in full paper colour
    street = A.get('streets')
    print(f"  {sc['id']}: {TW}x{TH}  ppd {ppd}  ~{km_per_px * 1000:.0f} m/px", flush=True)

    # ── land and lakes ──
    land, d = cv.mask()
    for (k, rings), at in read(os.path.join(NE, 'ne_10m_land'), bb): polys(d, [(r, cv.px(r)) for r in rings])
    lakes, dl = cv.mask(); lake_names = []
    for stem in ('ne_10m_lakes', 'ne_10m_lakes_north_america'):
        for (k, rings), at in read(os.path.join(NE, stem), bb):
            if stem == 'ne_10m_lakes' and sr(at, 0) > 9: continue
            polys(dl, [(r, cv.px(r)) for r in rings])
            if at.get('name') and stem == 'ne_10m_lakes' and sr(at, 9) <= 4:
                r = max(rings, key=lambda r: abs(signed_area(r))); lake_names.append((at['name'], abs(signed_area(r)), r))
    landm = ImageChops.subtract(cv.down(land), cv.down(lakes))
    if street:                                                                   # at street level the whole frame is land
        landm = Image.new('L', (TW, TH), 255); C['land'] = (229, 220, 198)
    L = np.asarray(landm, np.float32) / 255

    # water: slightly deeper away from the coast, plus engraved water-lines (the signature, now in blue ink)
    small = max(1, int(max(TW, TH) / 2400))
    Ls = np.asarray(landm.resize((TW // small, TH // small), Image.BOX), np.float32) / 255 > .5
    dsea = ndimage.distance_transform_edt(~Ls).astype(np.float32) * small
    dsea = np.asarray(Image.fromarray(dsea).resize((TW, TH), Image.BILINEAR))
    img = np.asarray(cv.img, np.float32).copy()
    deep = np.clip(dsea / (ppd * .9 + 1e-6), 0, 1)[..., None]
    img[:] = np.array(C['water'], np.float32) * (1 - deep) + np.array(C['water_deep'], np.float32) * deep
    if not street:
        sp = max(5.0, min(ppd * .07, 22.0))
        for i in range(1, 5):
            band = np.clip(1 - np.abs(dsea - i * sp) / .8, 0, 1) * (.42 * (1 - (i - 1) / 4.5)) * (1 - L)
            img += (np.array(C['wline'], np.float32) - img) * band[..., None]

    # land colour: focus countries in full paper, the rest a shade darker (only when a focus is given)
    land_col = np.array(C['land'], np.float32)
    landimg = np.empty_like(img); landimg[:] = land_col
    if focus:
        fm, df = cv.mask()
        for (k, rings), at in read(os.path.join(NE, 'ne_10m_admin_0_countries'), bb):
            if at['adm0_a3'] not in focus: polys(df, [(r, cv.px(r)) for r in rings])
        far = np.asarray(cv.down(fm), np.float32)[..., None] / 255
        landimg = landimg * (1 - far) + np.array(C['land_far'], np.float32) * far
    if A.get('relief', not street):
        R = relief(view, TW, TH); s = A.get('relief_k', .62 if ppd <= 250 else .25 if ppd <= 800 else .15)
        f = np.clip(1 + (R - 1) * s, .62, 1.10)[..., None]
        landimg *= f
    img = img * (1 - L[..., None]) + landimg * L[..., None]
    cv.img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

    # ── OpenStreetMap street level ──
    street_labels = []
    if street:
        G = json.load(open(os.path.join(DATA, street), encoding='utf-8'))['elements']
        mpm = ppd / 111320.0 * cv.SS                       # SS-pixels per metre (north-south; x uses the same projection scale)
        WID = {'motorway': 26, 'trunk': 22, 'primary': 20, 'secondary': 17, 'tertiary': 15, 'residential': 11, 'unclassified': 10,
               'living_street': 9, 'motorway_link': 12, 'trunk_link': 12, 'primary_link': 12, 'secondary_link': 11, 'tertiary_link': 10}
        geo = lambda e: np.array([[q['lon'], q['lat']] for q in e['geometry']], np.float64)
        pk, dp = cv.mask()
        for e in G:
            t = e.get('tags', {})
            if t.get('leisure') == 'park' and e.get('geometry'): dp.polygon(cv.px(geo(e)), fill=255)
        cv.put(pk, C['park'], .85)
        cs, dcs = cv.mask(); fl, dfl = cv.mask(); rl, drl = cv.mask(); rlw, drlw = cv.mask()
        names = {}
        for e in G:
            t = e.get('tags', {}); g = e.get('geometry')
            if not g: continue
            hw = t.get('highway'); rw = t.get('railway')
            if hw in WID:
                pts = cv.px(geo(e)); w = WID[hw] * mpm
                dcs.line(pts, fill=255, width=max(2, round(w + 3.4 * cv.SS)), joint='curve'); dfl.line(pts, fill=255, width=max(1, round(w)), joint='curve')
                if t.get('name') and hw in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential'):
                    names.setdefault(t['name'], []).append((hw, geo(e)))
            elif rw in ('rail', 'abandoned', 'disused') and t.get('service') not in ('yard', 'spur', 'siding'):
                pts = cv.px(geo(e)); drl.line(pts, fill=255, width=round(3.2 * cv.SS), joint='curve')
                for part in dashed(pts, [9 * cv.SS, 9 * cv.SS]): drlw.line(part, fill=255, width=round(1.4 * cv.SS))
        cv.put(cs, C['street_case']); cv.put(fl, C['street']); cv.put(rl, C['rail'], .85); cv.put(rlw, C['paper'], .9)
        rank = {'motorway': 0, 'trunk': 1, 'primary': 1, 'secondary': 2, 'tertiary': 3, 'residential': 4}
        for nm, segs in names.items():
            best = max(segs, key=lambda s: np.abs(np.diff(s[1], axis=0)).sum())
            g2 = best[1]; Lg = np.abs(np.diff(g2, axis=0)).sum()
            tot = sum(np.abs(np.diff(s[1], axis=0)).sum() for s in segs)
            if tot * ppd < 260: continue
            mid = g2[len(g2) // 2]; a0, a1 = g2[max(0, len(g2) // 2 - 1)], g2[min(len(g2) - 1, len(g2) // 2 + 1)]
            alts = []
            for hw_, g3 in sorted(segs, key=lambda s: -np.abs(np.diff(s[1], axis=0)).sum())[:14]:
                if len(g3) < 2: continue
                j = (len(g3) - 1) // 2; a0, a1 = g3[j], g3[j + 1]; m = (a0 + a1) / 2
                alts.append({'at': [round(float(m[0]), 6), round(float(m[1]), 6)], 'dir': [round(float((a1[0] - a0[0]) * cz), 7), round(float(a0[1] - a1[1]), 7)]})
            street_labels.append({'kind': 'street', 'name': nm, 'at': alts[0]['at'], 'dir': alts[0]['dir'], 'alts': alts, 'rank': rank[min(segs, key=lambda s: rank[s[0]])[0]], 'len': round(float(tot * ppd))})

    # ── OpenStreetMap overlay at metro scale (p.atlas.osm): rivers, major roads, town and suburb names ──
    osm_labels = []
    if A.get('osm'):
        G = json.load(open(os.path.join(DATA, A['osm']), encoding='utf-8'))['elements']
        geo = lambda e: np.array([[q['lon'], q['lat']] for q in e['geometry']], np.float64)
        rv, drv = cv.mask(); mc, dmc = cv.mask(); mf, dmf = cv.mask(); pr, dpr = cv.mask()
        for e in G:
            t = e.get('tags', {})
            if e['type'] == 'node':
                pl = t.get('place'); nm = t.get('name')
                if nm and lo0 <= e['lon'] <= lo1 and la0 <= e['lat'] <= la1:
                    osm_labels.append({'kind': 'city', 'name': nm, 'at': [e['lon'], e['lat']], 'rank': {'city': 3, 'town': 5, 'suburb': 7}.get(pl, 8), 'pop': float(t.get('population', '0').replace(',', '') or 0) if t.get('population', '0').replace(',', '').isdigit() else 0, 'cap': False})
                continue
            if not e.get('geometry'): continue
            pts = cv.px(geo(e))
            if t.get('waterway') == 'river': drv.line(pts, fill=255, width=round(2.6 * cv.SS), joint='curve')
            elif t.get('highway') in ('motorway', 'trunk'): dmc.line(pts, fill=255, width=round(5.4 * cv.SS), joint='curve'); dmf.line(pts, fill=255, width=round(3.2 * cv.SS), joint='curve')
            elif t.get('highway') == 'primary': dpr.line(pts, fill=255, width=round(1.7 * cv.SS), joint='curve')
        cv.put(rv, C['river']); cv.put(pr, C['road2'], .95); cv.put(mc, C['road_case']); cv.put(mf, C['road'])

    # ── rivers ──
    if A.get('rivers', True) and not street:
        rv, dr = cv.mask(); maxrank = 6 if span > 25 else 8 if span > 8 else 11
        for stem in ('ne_10m_rivers_lake_centerlines', 'ne_10m_rivers_north_america'):
            for (k, parts), at in read(os.path.join(NE, stem), bb):
                sr_ = sr(at, 10)
                if sr_ > maxrank: continue
                w = (at.get('strokeweig') or max(.35, 1.6 - sr_ * .12)) * (1.3 if span < 8 else 1.0) * cv.SS
                lines(dr, [cv.px(r) for r in parts], w)
        cv.put(rv, C['river'], .95)

    # ── coastlines (land side), over lakes too ──
    if not street:
        Lm = np.asarray(landm, np.float32) / 255
        edge = np.clip(Lm - ndimage.grey_erosion(Lm, size=(3, 3)), 0, 1)
        e = Image.fromarray((edge * 255 * .85).astype(np.uint8))
        cv.img = Image.composite(Image.new('RGB', (TW, TH), C['coast']), cv.img, e)

    # ── roads (Natural Earth; modern) ──
    if A.get('roads'):
        rc, drc = cv.mask(); rf, drf = cv.mask(); r2, dr2 = cv.mask()
        for (k, parts), at in read(os.path.join(NE, 'ne_10m_roads'), bb):
            t = at.get('type') or ''; sr_ = sr(at, 10)
            if t == 'Ferry Route' or sr_ > (8 if span > 4 else 10): continue
            seq = [cv.px(r) for r in parts]
            if t == 'Major Highway' or at.get('expressway') == 1:
                lines(drc, seq, 4.6 * cv.SS); lines(drf, seq, 2.6 * cv.SS)
            else: lines(dr2, seq, 1.5 * cv.SS)
        cv.put(r2, C['road2'], .9); cv.put(rc, C['road_case']); cv.put(rf, C['road'])

    # ── borders: states/provinces (dashed), countries (dash-dot, with a soft paper casing) ──
    seen0, seen1 = set(), set()
    if A.get('states', True) and not street:
        b1, d1 = cv.mask()
        for (k, parts), at in read(os.path.join(NE, 'ne_10m_admin_1_states_provinces_lines'), bb):
            if A.get('states_of') and at.get('adm0_a3') not in A['states_of']: continue
            lines(d1, [cv.px(r) for r in parts], 1.35 * cv.SS, [7 * cv.SS, 4.5 * cv.SS])
        cv.put(b1, C['border1'], .95)
    if A.get('countries', True) and not street:
        bc, dc = cv.mask(); b0, d0 = cv.mask()
        for (k, parts), at in read(os.path.join(NE, 'ne_10m_admin_0_boundary_lines_land'), bb):
            seq = [cv.px(r) for r in parts]; lines(dc, seq, 6 * cv.SS); lines(d0, seq, 2.3 * cv.SS, [12 * cv.SS, 4 * cv.SS, 2.5 * cv.SS, 4 * cv.SS])
        cv.put(bc, C['paper'], .45); cv.put(b0, C['border0'])

    # ── graticule on wide maps ──
    if span > 6 and not street:
        gm, dg = cv.mask(); stp = 10 if span > 30 else 5
        for lo in range(math.ceil(lo0 / stp) * stp, int(lo1) + 1, stp): lines(dg, [cv.px(np.array([[lo, la0], [lo, la1]]))], .9 * cv.SS, [5 * cv.SS, 6 * cv.SS])
        for la in range(math.ceil(la0 / stp) * stp, int(la1) + 1, stp):
            lines(dg, [cv.px(np.column_stack((np.linspace(lo0, lo1, 50), np.full(50, la))))], .9 * cv.SS, [5 * cv.SS, 6 * cv.SS])
        cv.put(gm, C['grat'], .28)

    # ── paper over everything ──
    im = np.asarray(cv.img, np.float32) * paper(TW, TH)[..., None]
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(out_png, optimize=False, compress_level=3)

    # ── labels the page will place (upright, collision-checked) ──
    inside = lambda lo, la: lo0 <= lo <= lo1 and la0 <= la <= la1
    labels = []
    if A.get('labels', True) and not street:
        for (k, g), at in read(os.path.join(NE, 'ne_10m_admin_0_countries'), bb):
            lx, ly = at.get('label_x'), at.get('label_y')
            if lx is None or not inside(lx, ly): continue
            if (at.get('min_label') or 0) > (5 if span < 10 else 4 if span < 30 else 3): continue
            labels.append({'kind': 'country', 'name': at['name'], 'at': [lx, ly], 'rank': at.get('labelrank') or 5, 'a3': at['adm0_a3']})
        if A.get('states', True):
            for (k, g), at in read(os.path.join(NE, 'ne_10m_admin_1_states_provinces'), bb):
                lx, ly = at.get('longitude'), at.get('latitude')
                if lx is None or not inside(lx, ly) or span > 45: continue
                if A.get('states_of') and at.get('adm0_a3') not in A['states_of']: continue
                if at.get('adm0_a3') not in ('USA', 'CAN', 'MEX', 'AUS', 'BRA') and not A.get('states_of'): continue
                labels.append({'kind': 'state', 'name': at['name'], 'at': [lx, ly], 'rank': at.get('labelrank') or 5, 'a3': at['adm0_a3']})
        maxsr = 2 if span > 40 else 4 if span > 18 else 6 if span > 7 else 8 if span > 2.5 else 10
        cities = []
        for (k, (x, y)), at in read(os.path.join(NE, 'ne_10m_populated_places_simple'), bb):
            if not inside(x, y) or sr(at, 10) > maxsr: continue
            cities.append({'kind': 'city', 'name': at['name'], 'at': [x, y], 'rank': sr(at, 10), 'pop': at.get('pop_max') or 0,
                           'cap': (at.get('featurecla') or '').startswith('Admin-0 capital')})
        cities.sort(key=lambda c: (c['rank'], -c['pop'])); labels += cities[:60]
        for nm, ar, r in lake_names:
            x0, y0 = r.min(axis=0); x1, y1 = r.max(axis=0); n = 240; sx = n / max(x1 - x0, 1e-9); sy = n / max(y1 - y0, 1e-9); s_ = min(sx, sy)
            mm = Image.new('L', (int((x1 - x0) * s_) + 3, int((y1 - y0) * s_) + 3), 0); ImageDraw.Draw(mm).polygon([((x - x0) * s_ + 1, (y1 - y) * s_ + 1) for x, y in r], fill=255)
            dd = ndimage.distance_transform_edt(np.asarray(mm) > 0); iy, ix = np.unravel_index(np.argmax(dd), dd.shape)
            c = np.array([x0 + (ix - 1) / s_, y1 - (iy - 1) / s_])
            if inside(*c) and ar > (.03 * span) ** 2: labels.append({'kind': 'water', 'name': nm, 'at': [round(float(c[0]), 4), round(float(c[1]), 4)], 'rank': 1})
    labels += street_labels + osm_labels

    # highlighted states / countries: outlines for the page
    shapes, shape_at = {}, {}
    for h in A.get('highlight', []):
        nm = h.get('admin1') or h.get('admin0'); stem = 'ne_10m_admin_1_states_provinces' if h.get('admin1') else 'ne_10m_admin_0_countries'
        for (k, rings), at in read(os.path.join(NE, stem), None):
            if at.get('name') == nm or at.get('admin') == nm:
                shapes[nm] = [thin(r, .5 / ppd) for r in rings if signed_area(r) <= 0]
                lp = (at.get('longitude'), at.get('latitude')) if h.get('admin1') else (at.get('label_x'), at.get('label_y'))
                shape_at[nm] = [lp[0], lp[1]]
                if h.get('admin1'): seen1.add(nm)
                break
        if nm not in shapes: raise SystemExit(f'highlight "{nm}" not found in Natural Earth ({stem})')

    # honesty note: are the borders on screen the borders of the story's year?
    note = []
    year = p.get('year')
    vis0, vis1 = set(), {}
    for (k, g), at in read(os.path.join(NE, 'ne_10m_admin_0_countries'), (lo0, la0, lo1, la1)): vis0.add(at['adm0_a3'])
    if A.get('states', True):
        for (k, g), at in read(os.path.join(NE, 'ne_10m_admin_1_states_provinces'), (lo0, la0, lo1, la1)):
            if at['adm0_a3'] in ADM1_DEFAULT: vis1[at['name']] = at['adm0_a3']
    if street: note.append('MODERN STREETS')
    elif year:
        since0 = 1903 if vis0 <= {'USA', 'CAN', 'MEX'} else 2011
        since1 = max([ADM1_SINCE.get(n, ADM1_DEFAULT[a]) for n, a in vis1.items()] or [0])
        if A.get('countries', True) and len(vis0) > 1 and year < since0 or A.get('states', True) and year < since1: note.append('MODERN BORDERS')
        if A.get('roads') and year < 2000: note.append('MODERN ROADS')
    json.dump({'id': sc['id'], 'view': view, 'ppd': ppd, 'TW': TW, 'TH': TH, 'labels': labels, 'shapes': shapes, 'shape_at': shape_at, 'note': ' · '.join(note),
               'visible': sorted(vis0)}, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f"    {len(labels)} labels, shapes {list(shapes)}, note '{' · '.join(note)}'", flush=True)


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--film', default=os.path.join(HERE, 'film.json')); ap.add_argument('--only', default=None); a = ap.parse_args()
    F = json.load(open(a.film, encoding='utf-8'))
    for sc in F['scenes']:
        if sc['type'] != 'map' or sc['p'].get('look') != 'atlas' or (a.only and sc['id'] != a.only): continue
        bake(sc, os.path.join(HERE, 'assets', f"atlas_{sc['id']}.png"), os.path.join(HERE, 'assets', f"atlas_{sc['id']}.json"))


if __name__ == '__main__':
    main()
