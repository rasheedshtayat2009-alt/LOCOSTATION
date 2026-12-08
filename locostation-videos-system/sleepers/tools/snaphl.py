#!/usr/bin/env python3
"""Rasheed History · snap highlight boxes to the ink of their words (used by tools/edit_src.py; standalone: prints a test).

OCR word boxes are loose: they often run a few pixels into the next word, so a highlight drawn from them covers one extra letter.
snap() reads the scan itself. In the line's band it finds the words (runs of ink separated by a word space), keeps the words that
lie mostly inside the box, and returns a box that starts at the first kept word's first stroke and ends at the last kept word's last
stroke (+ a hair of margin). Trailing thin ink that is still inside the original box (a line-end hyphen) stays with its word; a
word the box only grazes (the next word's first letter) is dropped. Vertical extent is kept as given.
"""
import json, os
import numpy as np
from PIL import Image

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_IM = {}


def _gray(M, doc):
    if doc not in _IM: _IM[doc] = np.asarray(Image.open(os.path.join(D, M[doc]['file'])).convert('L'), dtype=np.float32)
    return _IM[doc]


def snap(M, doc, box, margin=3):
    m = M[doc]; g = _gray(M, doc); c = m.get('crop') or [0, 0]; k = 1 / (m.get('src_per_px') or 1)
    x0, y0, x1, y1 = [(box[0] - c[0]) * k, (box[1] - c[1]) * k, (box[2] - c[0]) * k, (box[3] - c[1]) * k]
    h = y1 - y0; by0, by1 = int(max(0, y0 + h * .18)), int(min(g.shape[0], y1 - h * .18))
    sx0, sx1 = int(max(0, x0 - h * 2)), int(min(g.shape[1], x1 + h * 2))
    band = g[by0:by1, sx0:sx1]
    if band.size == 0: return box
    paper = np.percentile(band, 90); ink = band < paper * .62
    cnt = ink.sum(0); bh = by1 - by0
    thick = cnt >= max(3, bh * .12); any_ = cnt >= 1
    gap = max(6, h * .2)
    # words: runs of thick columns, merged across gaps narrower than a word space
    runs, s, last = [], None, None
    for i, t in enumerate(thick):
        if t:
            if s is None: s = i
            elif i - last > gap: runs.append([s, last]); s = i
            last = i
    if s is not None: runs.append([s, last])
    lx0, lx1 = x0 - sx0, x1 - sx0
    keep = [r for r in runs if (min(r[1], lx1) - max(r[0], lx0)) >= .5 * (r[1] - r[0] + 1)]
    if not keep: return box
    a, b = keep[0][0], keep[-1][1]
    while b + 1 < len(any_) and b + 1 < lx1 and any_[b + 1]: b += 1        # a hyphen or a comma tail still inside the box
    # a full stop or comma just after the last word ("B. F.", "J. D."): a small blob with no full-height stroke, close by
    full = g[int(max(0, y0)):int(min(g.shape[0], y1)), sx0:sx1] < paper * .62; fcnt = full.sum(0)
    i = b + 1; lim = min(len(any_), b + 1 + int(h * .3))
    while i < lim and fcnt[i] == 0: i += 1
    if i < lim and i < lx1 + h * .15:
        j = i
        while j + 1 < len(fcnt) and fcnt[j + 1] > 0: j += 1
        flat = fcnt[i:j + 1].max() <= h * .15                                        # a line-end hyphen: short and flat
        if (j - i + 1 <= h * .22 or (flat and j - i + 1 <= h * .45)) and not thick[i:j + 1].any() and fcnt[i:j + 1].max() <= h * .45: b = j
    nx0 = (sx0 + a - margin) / k + c[0]; nx1 = (sx0 + b + 1 + margin) / k + c[0]
    return [int(round(nx0)), box[1], int(round(nx1)), box[3]]


def snap_edit(E, M):
    """snap every 'hl' mark of every scene that names a document (document, magnify, newspaper marks; verdict strips)"""
    n = 0
    for s in E['scenes']:
        p = s['p']; groups = []
        if p.get('doc') in M: groups.append((p['doc'], p.get('marks', [])))
        for st in p.get('strips', []):
            if p.get('doc') in M: groups.append((p['doc'], st.get('marks', [])))
        for doc, marks in groups:
            for mk in marks:
                if mk.get('t') == 'hl' and not mk.get('nosnap'): mk['box'] = snap(M, doc, mk['box']); n += 1
    return n


if __name__ == '__main__':
    M = json.load(open(os.path.join(D, 'assets/manifest.json'), encoding='utf-8'))
    print(snap(M, 'pg_tinbox', [394, 766, 998, 829]), snap(M, 'pg_howe', [110, 2131, 314, 2191]))
