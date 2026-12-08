#!/usr/bin/env python3
"""Rasheed History · map ↔ voice-over check: every mark on a map lands on the word that names it, and only what is named is marked.

    python -I tools/mapsay.py [--edit edit.json]        (exit 1 on any ERROR; run before timeline.py)

Rules (channel decisions, 6–7 Dec 2026):
  1. A story place / area / ring appears ON the word that names it: its time is a word cue "@L88:lima" (an offset is fine),
     and that word is part of its name (or of its `say` alias, e.g. say: "Windy City"). A mark that is never spoken
     (a route waypoint, a reference point) must say so with say: false.
  2. City inside a state: "Lima, Ohio" → mark Lima only. The state is the city's address, never washed or ringed for it.
     An area highlight (state, country) is allowed only when the narration names that area on its own.
  3. Point at what is said: a place the narration names during the scene and the map can show (it is in the baked label sheet or
     in the scene's marks) should be marked — warned, not stopped, because a passing mention may be shown by the next scene.
  4. The red ring is for places, never for a person (footage freezes and prints carry a name plate instead).
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())
toks = lambda s: [norm(w) for w in re.split(r"[\s\-–—/.,]+", s) if norm(w)]
CUE = re.compile(r'^@(L\d+[a-z]?)(?:\.end|:([A-Za-z0-9\'-]+)(?:#\d+)?(?:\.end)?)?(?:[+-]\d+(?:\.\d+)?)?$')   # as tools/timeline.py


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--edit', default=os.path.join(HERE, 'edit.json')); a = ap.parse_args()
    E = json.load(open(a.edit, encoding='utf-8')); base = os.path.dirname(os.path.abspath(a.edit))
    LJ = json.load(open(os.path.join(base, 'audio', 'lines.json'), encoding='utf-8')); text = {L['id']: L['text'] for L in LJ}; order = [L['id'] for L in LJ]
    err = warn = 0
    def E_(m): nonlocal err; err += 1; print('ERROR', m)
    def W_(m): nonlocal warn; warn += 1; print('warn ', m)

    for sc in E['scenes']:
        if sc.get('type') != 'map': continue
        p, sid = sc.get('p', {}), sc['id']
        marks = [('place', m) for m in p.get('places', [])] + [('area', m) for m in p.get('highlight', [])] + [('ring', m) for m in p.get('rings', [])]
        lines = set()
        for c in [sc.get('t0'), sc.get('t1')] + [m.get('t') for _, m in marks]:
            if isinstance(c, str) and CUE.match(c): lines.add(CUE.match(c)[1])
        if lines: i0, i1 = min(order.index(l) for l in lines), max(order.index(l) for l in lines); lines = order[i0:i1 + 1]
        marked = set()
        for kind, m in marks:
            name = m.get('name') or m.get('label') or '?'; marked.add(norm(name)); t = m.get('t')
            if m.get('say') is False: continue
            names = toks(name) + toks(m.get('say') or '')
            c = CUE.match(t) if isinstance(t, str) else None
            if not c or not c[2]: E_(f'{sid}: {kind} "{name}" at {t!r} is not on a word — cue it on the word that names it ("@Lnn:{(toks(name) or ["word"])[0]}") or set say: false'); continue
            if norm(c[2]) not in names: E_(f'{sid}: {kind} "{name}" is cued on "{c[2]}", which is not part of its name (add say: "<spoken words>" if the narration calls it something else)')
            ln = text.get(c[1], '')
            if kind == 'area':
                if not re.search(r'\b' + re.escape(name) + r'\b', ln, re.I) and not (m.get('say') and re.search(re.escape(m['say']), ln, re.I)):
                    E_(f'{sid}: area "{name}" is washed but {c[1]} never names it — mark only what is said')
                elif re.search(r"\b[A-Z][\w.'’ -]+,\s+" + re.escape(name) + r'\b', ln):
                    E_(f'{sid}: {c[1]} says "…, {name}" — {name} is only the city\'s address: mark the city, not the state ({ln!r})')
        # spoken but not pointed at
        gaz = set()
        meta = os.path.join(base, 'assets', f'atlas_{sid}.json')
        if os.path.exists(meta):
            for l in json.load(open(meta, encoding='utf-8')).get('labels', []):
                if l.get('kind') in ('city', 'state', 'country'): gaz.add(l['name'])
        for L in lines:
            ln = text.get(L, '')
            for nm in sorted(gaz, key=len, reverse=True):
                if norm(nm) in marked or not re.search(r'\b' + re.escape(nm) + r'\b', ln): continue
                if re.search(r"\b[A-Z][\w.'’ -]+,\s+" + re.escape(nm) + r'\b', ln): continue      # "Lima, Ohio": the state is an address
                W_(f'{sid}: {L} names "{nm}" but the map does not point at it ({ln!r})')
    print(f'mapsay: {err} error(s), {warn} warning(s)')
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
