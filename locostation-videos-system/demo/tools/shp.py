"""Rasheed History · minimal ESRI shapefile + dBASE reader (no third-party GIS libraries).

    from shp import read
    for geom, attrs in read('ne_10m_lakes', bbox=(lo0, la0, lo1, la1)): ...

geom is ('point', (x, y)) or ('line' | 'poly', [ring, ...]) where a ring is an (n, 2) float64 array of lon, lat.
Records whose bounding box misses bbox are skipped before their points are read. Attributes come from the .dbf (UTF-8, per the .cpg).
"""
import struct
import numpy as np


def _dbf(path):
    with open(path, 'rb') as f:
        b = f.read()
    n, hl, rl = struct.unpack('<IHH', b[4:12])
    fields, o = [], 32
    while b[o] != 0x0D:
        name = b[o:o + 11].split(b'\0')[0].decode('ascii'); typ = chr(b[o + 11]); ln = b[o + 16]
        fields.append((name, typ, ln)); o += 32
    rows = []
    for i in range(n):
        r = hl + i * rl; p = r + 1; row = {}
        for name, typ, ln in fields:
            v = b[p:p + ln].decode('utf-8', 'replace').strip('\x00 '); p += ln
            if typ in 'NF':
                try: v = float(v) if v else None
                except ValueError: v = None
            row[name.lower()] = v
        rows.append(row)
    return rows


def read(stem, bbox=None):
    rows = _dbf(stem + '.dbf')
    with open(stem + '.shp', 'rb') as f:
        b = f.read()
    o, i = 100, 0
    while o < len(b):
        _, cl = struct.unpack('>ii', b[o:o + 8]); c = o + 8; o = c + cl * 2
        st = struct.unpack('<i', b[c:c + 4])[0]; at = rows[i]; i += 1
        if st == 0: continue
        if st in (1, 11, 21):
            x, y = struct.unpack('<dd', b[c + 4:c + 20])
            if bbox and not (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]): continue
            yield ('point', (x, y)), at; continue
        x0, y0, x1, y1 = struct.unpack('<4d', b[c + 4:c + 36])
        if bbox and (x1 < bbox[0] or x0 > bbox[2] or y1 < bbox[1] or y0 > bbox[3]): continue
        npart, npt = struct.unpack('<ii', b[c + 36:c + 44])
        parts = list(struct.unpack(f'<{npart}i', b[c + 44:c + 44 + 4 * npart])) + [npt]
        pts = np.frombuffer(b, '<f8', npt * 2, c + 44 + 4 * npart).reshape(-1, 2)
        kind = 'poly' if st in (5, 15, 25) else 'line'
        yield (kind, [pts[parts[k]:parts[k + 1]] for k in range(npart)]), at


def signed_area(r):
    x, y = r[:, 0], r[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
