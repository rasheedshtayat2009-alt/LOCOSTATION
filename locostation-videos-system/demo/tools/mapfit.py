"""Check map framing: project every place/ring/route point at each camera key (same maths as engine map.js);
report points off-frame (outside a safe margin) and whether the texture edge shows on screen."""
import json, math, sys, os
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080
F = json.load(open(os.path.join(HERE, 'film.json'), encoding='utf-8'))
want = set(sys.argv[1:])
for sc in F['scenes']:
    if sc['type'] != 'map' or (want and sc['id'] not in want): continue
    p = sc['p']; lo0, lo1, la0, la1 = p['view']; cz = math.cos((la0 + la1) / 2 * math.pi / 180); ppd = p.get('ppd', 72)
    TW, TH = (lo1 - lo0) * cz * ppd, (la1 - la0) * ppd; k0 = W / (p.get('span', lo1 - lo0) * cz * ppd)
    P = lambda lo, la: ((lo - lo0) * cz * ppd, (la1 - la) * ppd)
    tl = p.get('tilt', [34, 38]); dur = sc['t1'] - sc['t0']
    keys = p['keys']; ks = [(k['t'], *P(k['lon'], k['lat']), k.get('z', 1)) for k in keys]
    # sample: each key, plus midpoints
    samp = []
    for i, k in enumerate(ks):
        samp.append(k)
        if i + 1 < len(ks): n = ks[i + 1]; samp.append(tuple((a + b) / 2 for a, b in zip(k, n)))
    pts = [('P:' + q['name'], q['at'], q.get('t', 0)) for q in p.get('places', [])] + [('R:' + (r.get('label') or '?'), r['at'], r['t']) for r in p.get('rings', [])]
    for r in p.get('routes', []):
        for j, q in enumerate(r['pts']): pts.append((f"r{r['id']}{j}", q, r.get('t', 0)))
    print(f"== {sc['id']}  dur {dur:.1f}s  view {p['view']}")
    for t, cx, cy, z in samp:
        tilt = tl[0] + (tl[-1] - tl[0]) * min(1, max(0, t / dur)); th = math.radians(tilt); sn, cs = math.sin(th), math.cos(th); py, FL = H * .56, 2300; k = k0 * z
        def S(tx, ty):
            fx = (tx - cx) * k + W / 2; fy = (ty - cy) * k + H / 2; dy = fy - py; s = FL / (FL - dy * sn); return W / 2 + (fx - W / 2) * s, py + dy * cs * s
        def inv(sx, sy):
            v = sy - py; dy = v * FL / (cs * FL + v * sn); s = FL / (FL - dy * sn); fx = W / 2 + (sx - W / 2) / s; fy = py + dy
            return (fx - W / 2) / k + cx, (fy - H / 2) / k + cy
        edge = []
        for sx, sy, nm in [(0, H * .3, 'L-top'), (0, H, 'L-bot'), (W, H * .3, 'R-top'), (W, H, 'R-bot'), (W / 2, H, 'bottom'), (W / 2, H * .25, 'top')]:
            tx, ty = inv(sx, sy)
            if not (0 <= tx <= TW and 0 <= ty <= TH): edge.append(nm)
        out = []
        for nm, (lo, la), tt in pts:
            x, y = S(*P(lo, la))
            if not (90 < x < W - 90 and 110 < y < H - 90): out.append(f"{nm}({x:.0f},{y:.0f})")
        on = [f"{nm}({S(*P(*q))[0]:.0f},{S(*P(*q))[1]:.0f})" for nm, q, tt in pts if nm[:2] in ('P:', 'R:')]
        print(f"  t={t:5.2f} z={z:.2f}  EDGE:{','.join(edge) or '-'}  OFF:{' '.join(out) or '-'}")
        print(f"        {' '.join(on)}")
