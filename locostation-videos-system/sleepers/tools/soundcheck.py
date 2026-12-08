#!/usr/bin/env python3
"""Sound check: measure each layer of the mix, scene by scene, draw it, and flag balance faults.

    python -I audio/mix.py --stems && python -I tools/soundcheck.py [film dir]      → out/levels.png + a table + warnings

Reads out/stems/{voice,score,film,foley}.wav and out/mix.wav (pre-loudness levels; mux.sh then lifts everything to −14 LUFS together,
so the relations are what matter). Exits 1 if any rule fails:
  · under the narration the score stays ≥ 10 dB below the voice, and so do foley and film sound in 'bed' mode
  · archive film with sound 'full' is clearly heard (score ≥ 10 dB below it)
  · film sound 'bed' with no narration over it is not buried under the score
  · no stretch of ≥ 4 s is near-silent (< −60 dB) except where film.json music.silence asks for it
"""
import json, os, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw

D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
F = json.load(open(os.path.join(D, 'film.json'), encoding='utf-8')); SR = 48000
st = {}
for k in ('voice', 'score', 'film', 'foley'):
    p = os.path.join(D, 'out/stems', k + '.wav')
    if not os.path.exists(p): sys.exit('soundcheck: no stems — run audio/mix.py --stems first')
    x, SR = sf.read(p, dtype='float32'); st[k] = x.mean(1) if x.ndim == 2 else x
x, _ = sf.read(os.path.join(D, 'out/mix.wav'), dtype='float32'); st['mix'] = x.mean(1)
db = lambda x: float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)) if len(x) else -180.0


def lev(x, w=.25):
    n = int(w * SR); m = len(x) // n; return 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-7)


speech = np.zeros(len(st['mix']), bool)
for v in (F.get('vo') or {}).values(): speech[int(v['t'] * SR):int(v['end'] * SR)] = True
faults = []
print(f'{"scene":14}{"type":11}{"sound":6}' + ''.join(f'{k:>8}' for k in ('voice', 'score', 'film', 'foley', 'mix')))
for s in F['scenes']:
    a, z = int(s['t0'] * SR), int(s['t1'] * SR); sp, ns = speech[a:z], ~speech[a:z]
    row = {k: db(st[k][a:z]) for k in st}
    print(f'{s["id"][:13]:14}{s["type"][:10]:11}{(s["p"].get("sound") or "")[:5]:6}' + ''.join(f'{row[k]:8.1f}' for k in ('voice', 'score', 'film', 'foley', 'mix')))
    if sp.sum() > SR:
        v = db(st['voice'][a:z][sp])
        for k in ('score', 'foley', 'film'):
            l = db(st[k][a:z][sp])
            if l > v - 10: faults.append(f'{s["id"]}: {k} {l:.1f} dB under the narration ({v:.1f} dB) — less than 10 dB apart')
    if s['type'] == 'footage' and ns.sum() > 2 * SR and row['film'] > -100:
        f_, c_ = db(st['film'][a:z][ns]), db(st['score'][a:z][ns])
        if (s['p'].get('sound') or 'bed') == 'full' and c_ > f_ - 10: faults.append(f'{s["id"]}: film sound "full" {f_:.1f} dB but score {c_:.1f} dB — not clearly heard')
        if (s['p'].get('sound') or 'bed') == 'bed' and c_ > f_ + 3: faults.append(f'{s["id"]}: film sound buried ({f_:.1f} dB) under the score ({c_:.1f} dB)')
L = lev(st['mix']); hole = np.convolve(L < -60, np.ones(16), 'valid') >= 16
for a, z in (F.get('music') or {}).get('silence', []): hole[int(a * 4):int(z * 4)] = False
if hole[2:-8].any(): faults.append(f'near-silence of ≥ 4 s at {np.argmax(hole[2:-8]) / 4 + .5:.1f} s')

W, H, X0, Y0 = 1800, 560, 60, 30; img = Image.new('RGB', (W, H), (21, 21, 21)); d = ImageDraw.Draw(img)
px = lambda t: X0 + t / F['dur'] * (W - X0 - 20); py = lambda v: Y0 + (-8 - v) / 62 * (H - Y0 - 40)
for v in (F.get('vo') or {}).values(): d.rectangle([px(v['t']), Y0, px(v['end']), H - 40], fill=(40, 38, 32))
for v in range(-10, -71, -10): d.line([X0, py(v), W - 20, py(v)], fill=(45, 45, 45)); d.text((8, py(v) - 6), f'{v} dB', fill=(150, 150, 150))
LONG = F['dur'] > 200; WIN = 2.0 if LONG else .25                                 # long films: 2 s windows, chapter names only
for s in [s for s in F['scenes'] if not LONG or s['type'] == 'chapter']: d.line([px(s['t0']), Y0, px(s['t0']), H - 40], fill=(90, 90, 90)); d.text((px(s['t0']) + 4, Y0 + 2), (s['p'].get('title') or s['p'].get('name') or s['id'] if LONG else s['id'] + (' · ' + s['p']['sound'] if s['p'].get('sound') else ''))[:18], fill=(200, 200, 200))
col = {'mix': (110, 110, 110), 'voice': (235, 228, 205), 'score': (111, 168, 220), 'film': (224, 160, 64), 'foley': (210, 80, 80)}
for k in col:
    Lk = np.maximum(lev(st[k], WIN), -70); d.line([(px(i * WIN + WIN / 2), py(v)) for i, v in enumerate(Lk)], fill=col[k], width=4 if k == 'mix' else 2)
for i, k in enumerate(col): d.rectangle([X0 + i * 130, H - 28, X0 + i * 130 + 18, H - 14], fill=col[k]); d.text((X0 + i * 130 + 24, H - 28), k, fill=(220, 220, 220))
for t in range(0, int(F['dur']) + 1, 10 if F['dur'] < 200 else 60): d.text((px(t) - 6, H - 46), str(t), fill=(150, 150, 150))
img.save(os.path.join(D, 'out/levels.png'))
print('\n'.join('  ✗ ' + f for f in faults) or '  ✓ balance OK'); print('→ out/levels.png')
sys.exit(1 if faults else 0)
