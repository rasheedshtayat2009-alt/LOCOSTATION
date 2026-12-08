"""Find the tightest map camera (lon, lat, z) that keeps given points + their labels inside the safe frame and shows no texture edge.
Same projection as engine map.js. Import: solve(V, items, zmax=2.2) with items = [(lon, lat, label, side, kind)]."""
import math
W, H = 1920, 1080
SAFE = (70, 150, W - 70, H - 95)
def mk(V, lon, lat, z, tilt):
    lo0, lo1, la0, la1 = V['view']; ppd = V['ppd']; cz = math.cos((la0 + la1) / 2 * math.pi / 180)
    TW, TH = (lo1 - lo0) * cz * ppd, (la1 - la0) * ppd; k = W / (V['span'] * cz * ppd) * z
    P = lambda lo, la: ((lo - lo0) * cz * ppd, (la1 - la) * ppd)
    cx, cy = P(lon, lat); th = math.radians(tilt); sn, cs = math.sin(th), math.cos(th); py, FL = H * .56, 2300
    def S(lo, la):
        tx, ty = P(lo, la); fx = (tx - cx) * k + W / 2; fy = (ty - cy) * k + H / 2; dy = fy - py; s = FL / (FL - dy * sn); return W / 2 + (fx - W / 2) * s, py + dy * cs * s
    def edge():
        for sx, sy in [(0, H * .3), (0, H), (W, H * .3), (W, H), (W / 2, H), (W / 2, H * .25), (0, H * .6), (W, H * .6)]:
            v = sy - py; dy = v * FL / (cs * FL + v * sn); s = FL / (FL - dy * sn); fx = W / 2 + (sx - W / 2) / s; fy = py + dy
            tx, ty = (fx - W / 2) / k + cx, (fy - H / 2) / k + cy
            if not (0 <= tx <= TW and 0 <= ty <= TH): return True
        return False
    return S, edge
def boxes(S, items):
    for lon, lat, label, side, kind in items:
        x, y = S(lon, lat)
        if kind == 'pt' or not label: yield (x - 12, y - 12, x + 12, y + 12); continue
        cw = 19 if kind == 'ring' else 16; off = 52 if kind == 'ring' else 16; L = off + len(label) * cw
        yield (min(x - 36, x + side * L), y - 36, max(x + 36, x + side * L), y + 36 + (26 if kind == 'ring' else 0))
def ok(V, lon, lat, z, items, tilts):
    for t in tilts:
        S, edge = mk(V, lon, lat, z, t)
        if edge(): return False
        for a, b, c, d in boxes(S, items):
            if a < SAFE[0] or b < SAFE[1] or c > SAFE[2] or d > SAFE[3]: return False
    return True
def solve(V, items, zmax=2.2, zmin=.3):
    tilts = V.get('tilt', [34, 38]); lons = [i[0] for i in items]; lats = [i[1] for i in items]
    clo, cla = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2; ex = max(max(lons) - min(lons), max(lats) - min(lats), 2)
    z = zmax
    while z >= zmin:
        st = ex / 30; best = None
        for i in range(-24, 25):
            for j in range(-24, 25):
                lo, la = clo + i * st, cla + j * st
                if ok(V, lo, la, z, items, tilts):
                    d = i * i + j * j
                    if best is None or d < best[0]: best = (d, lo, la)
        if best: return round(best[1], 2), round(best[2], 2), round(z, 2)
        z -= .02
    return None
