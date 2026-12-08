#!/usr/bin/env python3
"""Rasheed History · translated captions timed from the narration: audio/captions_<lang>.json → out/film.<lang>.srt + out/captions_<lang>.ass

    python -I tools/captions.py --lang ar [--font "Segoe UI"] [--size 54]

captions_<lang>.json: {"L12": [[text, null], [text, "anchor"]], ...}, one entry per narration line. A line may be split into parts;
each later part starts on its anchor word (the script's spelling, as in audio/vo/words.json). When the anchor occurs more than once
in the line, the occurrence nearest to where the part falls by length is used. Times come from film.json (line in/out) and the word
stamps, so captions follow the narrator, not a guess. The .ass is for burning in (review copies); the .srt is the sidecar.
"""
import argparse, json, os, re, sys

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower().replace('’', "'"))


def ts_srt(t): t = max(0, t); return f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)) % 1000:03d}'
def ts_ass(t): t = max(0, t); return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}.{int(round(t % 1 * 100)) % 100:02d}'


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--lang', default='ar'); ap.add_argument('--font', default='Segoe UI'); ap.add_argument('--size', type=int, default=54)
    ap.add_argument('--margin', type=int, default=118); ap.add_argument('--side', type=int, default=540); a = ap.parse_args()
    F = json.load(open(os.path.join(D, 'film.json'), encoding='utf-8')); V = F['vo']
    WD = json.load(open(os.path.join(D, 'audio/vo/words.json'), encoding='utf-8'))
    C = {k: v for k, v in json.load(open(os.path.join(D, f'audio/captions_{a.lang}.json'), encoding='utf-8')).items() if not k.startswith('_')}
    missing = [k for k in V if k not in C]
    if missing: sys.exit(f'captions: no {a.lang} text for {missing}')
    ids = list(V); cues = []
    for n, lid in enumerate(ids):
        t0, t1 = V[lid]['t'], V[lid]['end']; nxt = V[ids[n + 1]]['t'] if n + 1 < len(ids) else F['dur']
        parts = C[lid]; tot = sum(len(p[0]) for p in parts); acc = 0; starts = []
        for i, (txt, anc) in enumerate(parts):
            if i == 0: starts.append(t0)
            else:
                ws = [(w, s) for w, s, e in WD[lid] if norm(w) == norm(anc)]
                if not ws: sys.exit(f'captions: anchor {anc!r} not in {lid}: {[w[0] for w in WD[lid]]}')
                want = t0 + (t1 - t0) * acc / tot
                starts.append(min((t0 + s for _, s in ws if t0 + s > starts[-1] + .4), key=lambda x: abs(x - want), default=t0 + ws[-1][1]))
            acc += len(txt)
        for i, (txt, _) in enumerate(parts):
            end = starts[i + 1] if i + 1 < len(parts) else min(t1 + .35, nxt - .05)
            cues.append((starts[i], max(end, starts[i] + .9), txt))
    os.makedirs(os.path.join(D, 'out'), exist_ok=True)
    with open(os.path.join(D, f'out/film.{a.lang}.srt'), 'w', encoding='utf-8') as f:
        for i, (s, e, t) in enumerate(cues, 1): f.write(f'{i}\n{ts_srt(s)} --> {ts_srt(e)}\n{t}\n\n')
    rtl = a.lang in ('ar', 'fa', 'ur', 'he')
    head = ('[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
            f'Style: Cap,{a.font},{a.size},&H00F2F2F2,&H00FFFFFF,&H48000000,&H00000000,1,0,0,0,100,100,0,0,3,12,0,2,{a.side},{a.side},{a.margin},1\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    with open(os.path.join(D, f'out/captions_{a.lang}.ass'), 'w', encoding='utf-8-sig') as f:
        f.write(head)
        for s, e, t in cues: f.write(f'Dialogue: 0,{ts_ass(s)},{ts_ass(e)},Cap,,0,0,0,,{chr(0x202B) + t + chr(0x202C) if rtl else t}\n')
    print(f'captions: {len(cues)} cues ({a.lang}) → out/film.{a.lang}.srt, out/captions_{a.lang}.ass')


if __name__ == '__main__':
    main()
