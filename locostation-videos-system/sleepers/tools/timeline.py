#!/usr/bin/env python3
"""Rasheed History · timeline compiler: edit.json + narration timings → film.json (+ audio/cues.json for the .srt)

    python -I tools/timeline.py [--edit edit.json] [--vo audio/vo] [--out film.json]

The edit is written against the narration, never against hand-typed seconds:
  lines   [{"id": "L1", "gap": 0.6}, ...]   order of the voice lines and the pause *before* each one
  start   seconds before the first line (the cold open's breath),   tail   seconds after the last line
  scenes  [{id, type, t0, t1?, cam?, trans?, p}]   t1 defaults to the next scene's t0
A time may be a number or a cue string:
  "@L3"        start of line L3            "@L3.end"   end of L3
  "@L3:dew"    start of the first word of L3 that reads "dew" (case and punctuation ignored); "@L3:dew#2" the 2nd one
  "@L3:dew.end" end of that word           any cue may add an offset: "@L3:dew-0.2", "@L4.end+0.6";  "@end" = film end
Cues in t0/t1 are absolute; cues anywhere inside a scene's p are made local to that scene (seconds after its t0),
so a scene module only ever sees local times. Anything unresolvable stops the build with the offending path.
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUE = re.compile(r'^@(?P<ref>end|L\d+[a-z]?)(?:(?P<end>\.end)|:(?P<word>[A-Za-z0-9\'-]+)(?:#(?P<n>\d+))?(?P<wend>\.end)?)?(?P<off>[+-]\d+(?:\.\d+)?)?$')
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--edit', default=os.path.join(HERE, 'edit.json')); ap.add_argument('--vo', default=os.path.join(HERE, 'audio', 'vo'))
    ap.add_argument('--out', default=os.path.join(HERE, 'film.json')); a = ap.parse_args()
    E = json.load(open(a.edit, encoding='utf-8'))
    dur = json.load(open(os.path.join(a.vo, 'dur.json')))
    words = json.load(open(os.path.join(a.vo, 'words.json'), encoding='utf-8')) if os.path.exists(os.path.join(a.vo, 'words.json')) else {}
    LJ = json.load(open(os.path.join(HERE, 'audio', 'lines.json'), encoding='utf-8'))
    texts = {L['id']: L['text'] for L in LJ}; subs = {L['id']: L.get('sub') for L in LJ}

    # place the lines
    t, VO = E.get('start', 0.5), {}
    if E.get('vo_file'):
        # one continuous recording (the narrator's own take): lines keep their times in the file, offset by `start`;
        # the pacing is the narrator's — the edit never re-spaces it
        for L in LJ: VO[L['id']] = {'t': round(t + L['t'], 3), 'end': round(t + L['end'], 3)}
        t += dur['_file']
    else:
        for i, L in enumerate(E['lines']):
            if i: t += L.get('gap', 0.6)
            VO[L['id']] = {'t': round(t, 3), 'end': round(t + dur[L['id']], 3)}; t += dur[L['id']]
    END = round(t + E.get('tail', 3.0), 3)

    def cue(s, where):
        m = CUE.match(s)
        if not m: sys.exit(f'timeline: bad cue {s!r} at {where}')
        if m['ref'] == 'end': v = END
        else:
            L = VO.get(m['ref']) or sys.exit(f'timeline: unknown line {m["ref"]} at {where}')
            if m['end']: v = L['end']
            elif m['word']:
                W = [w for w in words.get(m['ref'], []) if norm(w[0]) == norm(m['word'])]
                n = int(m['n'] or 1)
                if len(W) < n: sys.exit(f'timeline: word {m["word"]!r} #{n} not found in {m["ref"]} (at {where}); words: {[w[0] for w in words.get(m["ref"], [])]}')
                v = L['t'] + max(0.0, W[n - 1][2 if m['wend'] else 1])
            else: v = L['t']
        return round(v + float(m['off'] or 0), 3)

    def walk(o, base, where):
        if isinstance(o, str) and o.startswith('@'): return round(cue(o, where) - base, 3)
        if isinstance(o, list): return [walk(v, base, f'{where}[{i}]') for i, v in enumerate(o)]
        if isinstance(o, dict): return {k: walk(v, base, f'{where}.{k}') for k, v in o.items()}
        return o

    S = E['scenes']
    for s in S: s['t0'] = cue(s['t0'], s['id'] + '.t0') if isinstance(s['t0'], str) else s['t0']
    for i, s in enumerate(S):
        t1 = s.get('t1', S[i + 1]['t0'] if i + 1 < len(S) else END)
        s['t1'] = cue(t1, s['id'] + '.t1') if isinstance(t1, str) else t1
        if s['t1'] <= s['t0']: sys.exit(f'timeline: scene {s["id"]} ends before it starts ({s["t0"]} → {s["t1"]})')
        for k in ('p', 'cam'):
            if k in s: s[k] = walk(s[k], s['t0'], f'{s["id"]}.{k}')
    film = {'title': E.get('title', ''), 'fps': E.get('fps', 24), 'dur': END, 'grain': E.get('grain', .045), 'fade_out': E.get('fade_out', 1.2),
            'vo': VO, 'vo_file': E.get('vo_file'), 'start': E.get('start', 0.5), 'scenes': S, 'music': walk(E.get('music', {}), 0, 'music'), 'events': walk(E.get('events', []), 0, 'events')}
    json.dump(film, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # subtitle cues: one per sentence, timed from the word stamps (sidecar .srt; this style does not burn subtitles in)
    cues = []
    for lid, L in VO.items():
        text = subs.get(lid) or texts[lid]
        # sentence ends, but never after an initial ("H. H.", "B. F.") or a short title ("St.", "Mr.", "Mrs.", "Dr.")
        sents = [x for x in re.split(r'(?<!\b[A-Z]\.)(?<!\bSt\.)(?<!\bMr\.)(?<!\bDr\.)(?<!\bMrs\.)(?<=[.!?”"])\s+(?=[A-Z“"])', text) if x]
        starts = [L['t'] + max(0, w[1]) for w in words.get(lid, [])]
        n, acc, d = sum(len(x) for x in sents), 0, L['end'] - L['t']
        b = [L['t']]
        for x in sents[:-1]:
            acc += len(x); tgt = L['t'] + d * acc / n
            b.append(min(starts, key=lambda s: abs(s - tgt)) if starts else tgt)
        b.append(L['end'])
        for i, x in enumerate(sents): cues.append({'t0': round(b[i], 3), 't1': round(b[i + 1] + (.25 if i == len(sents) - 1 else 0), 3), 'text': x})
    os.makedirs(os.path.join(HERE, 'audio'), exist_ok=True)
    json.dump(cues, open(os.path.join(HERE, 'audio', 'cues.json'), 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    print(f'film.json: {len(S)} scenes, {END:.2f} s; lines ' + ', '.join(f'{k}@{v["t"]:.2f}' for k, v in VO.items()))


if __name__ == '__main__':
    main()
