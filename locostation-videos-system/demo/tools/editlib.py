"""Rasheed History · shared helpers for writing an edit in Python (one file per section imports *). Every time is a narration cue ("@L12:word")."""
import re

SC = []


def scene(id, type, t0, p, trans=None, cam=None, t1=None):
    assert not any(s['id'] == id for s in SC), f'duplicate scene id {id}'
    s = {'id': id, 'type': type, 't0': t0}
    if t1: s['t1'] = t1
    if trans: s['trans'] = trans if isinstance(trans, dict) else {'type': trans, 'dur': {'cut': 0, 'dissolve': .6, 'dip': .5, 'mask': .6, 'focus': .6, 'band': .7, 'sweep': .6}.get(trans, .5)}
    if cam: s['cam'] = cam
    s['p'] = p; SC.append(s); return s


def pad(b, px=14, py=10): return [b[0] - px, b[1] - py, b[2] + px, b[3] + py]
def around(boxes, mx=160, my=220, W=1e9, H=1e9):
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes); x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    return [max(0, x0 - mx), max(0, y0 - my), min(W, x1 + mx), min(H, y1 + my)]
def shift(cue, d):
    if not isinstance(cue, str): return round(cue + d, 3)
    m = re.match(r'^(.*?)([+-]\d+(?:\.\d+)?)?$', cue); base, off = m.group(1), float(m.group(2) or 0) + d
    return f'{base}{off:+.2f}' if abs(off) > 1e-9 else base
def hl(boxes, at, step=.35): return [{'t': 'hl', 'box': pad(b, 8, 4), 'at': shift(at, step * i)} for i, b in enumerate(boxes)]


# ── map views (textures baked by tools/mapbake.py from edit.json) ──
EAST = {'view': [-101, -64, 28, 49], 'ppd': 150, 'span': 24, 'tilt': [32, 36]}
WEST = {'view': [-132, -90, 27, 53], 'ppd': 120, 'span': 20, 'tilt': [32, 36]}
USA = {'view': [-140, -55, 15, 55], 'ppd': 60, 'span': 44, 'tilt': [30, 36]}
WORLD = {'view': [-95, 70, -56, 68], 'ppd': 30, 'span': 90, 'tilt': [26, 32]}
EUROPE = {'view': [-12, 38, 34, 60], 'ppd': 90, 'span': 30, 'tilt': [30, 36]}


def chap(num, line, title, sub):
    """chapter card under the spoken name: it is up before the name is said and holds through the pause after it"""
    return scene(f'ch_{num}', 'chapter', f'@L{line}-0.8', {'num': num, 'title': title, 'sub': sub, 'at': .15}, trans='dip')


def char(id, photo, at, name=None, role=None, side='left', w=520, card=None, crop=None, trans='mask', rot=None, nameAt=.3, extra=None,
         ht=True, tagAt=.6, y=500, x=None):
    pr = {'w': w, 'y': y, 'rot': rot if rot is not None else (-.02 if side == 'left' else .018)}
    if x is not None: pr['x'] = x
    p = {'photo': photo, 'side': side, 'print': pr, 'halftone': {'cell': 8, 'a': .09} if ht else False, 'tagAt': tagAt}
    if crop: p['crop'] = crop
    if name: p.update(name=name, role=role or '', nameAt=nameAt)
    if card: p['card'] = card
    if extra: p['extra'] = extra
    return scene(id, 'character', at, p, trans=trans)


def card(tab, head, at, lines): return {'tab': tab, 'head': head, 'at': at, 'lines': lines}


def par(id, photo, at, slug=None, crop=None, move='push', trans='dissolve', base=.8, layers=None, focus=(960, 540), to=None, z=(1.0, 1.07),
        slugAt=.3, tagAt=.7, overscan=1.06):
    p = {'photo': photo, 'base': base, 'overscan': overscan, 'layers': layers or [], 'tagAt': tagAt}
    if crop: p['crop'] = crop
    if slug: p.update(slug=slug, slugAt=slugAt)
    z0, z1 = (z if move == 'push' else (z[1], z[0]))
    return scene(id, 'parallax', at, p, trans=trans, cam={'move': move, 'focus': list(focus), 'to_focus': list(to or focus), 'z0': z0, 'z1': z1})


def desk(id, doc, at, w=900, x=960, y=540, rot=-.01, shots=None, marks=None, prints=None, slug=None, slugAt=.4, tagAt=.8, trans='cut',
         enter='slide', frm='right', name=None, role=None, nameAt=.3, nameOut=None, kind='document', crop=None, spot=None):
    p = {'doc': doc, 'place': {'w': w, 'x': x, 'y': y, 'rot': rot},
         'enter': {'type': enter, 'from': frm, 'dur': .7} if enter == 'slide' else ({'type': enter, 'dur': .7} if enter != 'none' else {'type': 'none'}),
         'shots': shots or [{'t': 0, 'box': 'all', 'z': 1.0}, {'t': 6, 'box': 'all', 'z': 1.04}], 'tagAt': tagAt}
    if crop: p['crop'] = crop
    if marks: p['marks'] = marks
    if prints: p['prints'] = prints
    if spot: p['spot'] = spot
    if slug: p.update(slug=slug, slugAt=slugAt)
    if name: p.update(name=name, role=role or '', nameAt=nameAt, **({'nameOut': nameOut} if nameOut else {}))
    return scene(id, kind, at, p, trans=trans)


def typo(id, at, lines, trans='dip', rule=1.0, lh=84, bg=None, sync=False):
    """lines: [(text, at, size, extra-dict)]. Unless sync, the first line rises at once (.3 s in): a statement card is never an empty frame."""
    L = []
    if not sync and lines: lines = [(lines[0][0], .3, *lines[0][2:])] + list(lines[1:])
    for t in lines:
        text, a, s = t[0], t[1], t[2]; d = {'text': text, 'at': a, 's': s}
        if len(t) > 3: d.update(t[3])
        L.append(d)
    p = {'lines': L, 'lh': lh}
    if rule is not None: p['rule'] = {'at': rule, 'w': 120}
    if bg: p['bg'] = bg
    return scene(id, 'typography', at, p, trans=trans)


SUBL = {'f': 'mono', 'c': 'text2', 'ls': 4, 'caps': True, 'lh': 66}   # small mono line under a typography statement


def mapsc(id, at, V, keys, places=None, routes=None, rings=None, signals=None, slug=None, trans='dissolve', slugAt=.3):
    p = dict(V); p['keys'] = keys
    if places: p['places'] = places
    if routes: p['routes'] = routes
    if rings: p['rings'] = rings
    if signals: p['signals'] = signals
    if slug: p.update(slug=slug, slugAt=slugAt)
    return scene(id, 'map', at, p, trans=trans)


def key(t, lon, lat, z): return {'t': t, 'lon': lon, 'lat': lat, 'z': z}
def place(name, lon, lat, t, side=None, **kw):
    d = {'name': name, 'at': [lon, lat], 't': t, **kw}
    if side is not None: d['side'] = side
    return d


import json as _json, os as _os
_MAN = _json.load(open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'assets', 'manifest.json'), encoding='utf-8'))
def have(*ids): return all(i in _MAN for i in ids)
def size(i): return _MAN[i]['w'], _MAN[i]['h']
