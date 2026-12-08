#!/usr/bin/env python3
"""RASHEED HISTORY VIDEOS SYSTEM · the sound of any film → out/mix.wav (48 kHz stereo)

    python -I audio/mix.py [--stems]  (after tools/timeline.py and node $LIB/core/render/events.mjs <film>)
    --stems also writes out/stems/{score,film,foley,voice}.wav (as they sit in the mix, before the limiter) for checking or re-balancing

Nothing here knows the story. Everything is read from film.json (scenes, narration times, optional "music" block) and events.json
(what happens on screen), so the same code scores a 40-second test, a 10-minute case or a 30-minute compilation, made of documents,
photographs, maps, archive film or all of them.

LAYERS (top to bottom of importance)
  1. Narration: the producer's recording(s), levelled only, never re-timed. One file (film.json vo_file, placed at start) or one file
     per line (audio/vo/<line id>.wav|mp3|flac, placed at each line's time).
  2. Archive film's own sound: footage scenes with p.sound 'bed' (default: the real soundtrack, ~−26 dB on its own, ~−36 dB under narration, the score 5 dB lower over it) or
     'full' (heard as the film: a speech, a crowd, gunfire, best in a pause of the narration); 'off' for none. Cut exactly with the
     picture's shots (tools/clipprep.py extracts the same seconds), short fades at every cut, silence on a freeze.
  3. Foley (tools/foley.py): one synthesised sound per motivated on-screen event: paper, marker dot on a map, the ring's pen stroke,
     route line, typewriter, shutter on a photograph or a freeze, clock, thread. Cuts inside real film, transitions and dissolves are
     silent. A gate scene with no sound of its own gets a faint projector run.
  4. Score: CC0 orchestral samples (core/audio/sampler: VSCO 2 CE, VCSL) written from the edit:
       sections   the chapters (scenes of type "chapter"); without chapters, spans of ~75 s cut at scene starts; or music.sections
       key        one minor key per section (D C E G A F B B♭ in turn), or music.key for the whole film
       bed        low strings, chords i–VI–iv–V changing every ~16 s, slow attacks
       motion     chosen from what the section shows, unless music.sections[i].motion says otherwise:
                    'travel'  a harp figure       — mostly maps and routes
                    'pulse'   pizzicato pulse     — chronology: documents, newspapers, timelines, archive film
                    'tension' low spiccato        — verdicts, comparisons, reconstructions, or mood "tension"
                    'still'   bed and single harp notes only — mood "somber" (deaths, victims), or very short films
       colour     a document gets a thin high tremolo; a person's first picture one harp note; a chapter card bowed vibraphone + timpani
       rests      the motion stops on typography and verdict cards and under archive film with 'full' sound, so words and real voices land
       silence    the score fades out before every verdict (only the room and the timpani stroke remain) and in music.silence ranges
       ending     the closing board (connections/resolution) gets four slow chords and a harp line when the red thread lands;
                  the film ends on the tonic
  Mix: score −8 dB and foley −3 dB under every spoken sentence (300 ms smoothing), then per sentence every layer is held ≥ 13 dB under
  that sentence of narration (keep_under), whatever the section's density or the reel's loudness; film sound 'bed' ducks further under speech;
  room tone everywhere it is not replaced (a scene may ask for p.ambience 'sea', 'court', 'yard' or 'workshop' explicitly); 4× true-peak limiter.
  Final loudness (−14 LUFS, −1 dBTP) is set by core/render/mux.sh.

film.json "music" (all optional, cue strings already resolved by timeline.py):
  {"key": "D", "mood": "investigation" | "tension" | "somber", "level": 1.0, "off": false,
   "sections": [{"t": 0, "key": "E", "motion": "pulse", "mood": "tension"}, ...], "silence": [[t0, t1], ...]}
"""
import gc, json, os, sys
import numpy as np, soundfile as sf, soxr
from scipy.ndimage import uniform_filter1d, maximum_filter1d, minimum_filter1d
from scipy.signal import resample_poly

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.environ.get('LIB') or os.path.join(os.path.dirname(D), 'lib', 'lemo-opuscar')
sys.path[:0] = [LIB, D]
from core.audio import sampler as S
from core.audio.sfx import SR, add, limit
from tools.foley import place, ambience

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
F = json.load(open(os.path.join(D, 'film.json'), encoding='utf-8')); DUR = F['dur']; N = int(DUR * SR)
EV = json.load(open(os.path.join(D, 'events.json'), encoding='utf-8'))['ev'] if os.path.exists(os.path.join(D, 'events.json')) else []
SCN = F['scenes']; VO = {k: (v['t'], v['end']) for k, v in (F.get('vo') or {}).items()}
MUS = F.get('music') or {}
NOTE = {'C': 36, 'C#': 37, 'Db': 37, 'D': 38, 'D#': 39, 'Eb': 39, 'E': 40, 'F': 41, 'F#': 42, 'Gb': 42, 'G': 31, 'G#': 32, 'Ab': 32, 'A': 33, 'A#': 34, 'Bb': 34, 'B': 35}
CYCLE = [38, 36, 40, 31, 33, 41, 35, 34]                                   # D C E G A F B B♭ (bass roots, MIDI)
PROG = [(0, 'm'), (8, 'M'), (5, 'm'), (7, 'M')]                              # i – VI – iv – V
S.seed(sum(map(ord, F.get('title', 'rasheed'))) % 10007)
db = lambda x: 10 ** (x / 20)
scene_at = lambda t: next((s for s in reversed(SCN) if s['t0'] <= t), SCN[0])


def chord_at(root, k):
    o, q = PROG[k % 4]; r = root + o
    return r, [r, r + (3 if q == 'm' else 4), r + 7]


# ── sections ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def sections():
    end_sc = next((s for s in reversed(SCN) if s['type'] in ('resolution', 'connections') and s['t0'] > DUR * .6), None)
    t_out = end_sc['t0'] if end_sc and end_sc['type'] == 'resolution' else None
    if MUS.get('sections'):
        B = [dict(sec) for sec in MUS['sections']]
    elif any(s['type'] == 'chapter' for s in SCN):
        B = [{'t': s['t0'], 'chapter': True} for s in SCN if s['type'] == 'chapter']
        if B[0]['t'] > 3: B.insert(0, {'t': 0.0, 'cold': True})
    else:                                                                      # no chapters: spans of ~75 s cut at scene starts, earlier
        span = MUS.get('span', 75); B = [{'t': 0.0}]                           # (after ~30 s) where the film changes kind, e.g. maps → archive film
        for a, s in zip(SCN, SCN[1:]):
            el, left = s['t0'] - B[-1]['t'], DUR - s['t0']
            if (el >= span and left >= span * .4) or (el >= 30 and left >= 20 and WEIGHT.get(a['type']) != WEIGHT.get(s['type'])): B.append({'t': s['t0']})
    for i, b in enumerate(B): b['t1'] = B[i + 1]['t'] if i + 1 < len(B) else (t_out or DUR)
    chapters = any(b.get('chapter') for b in B)
    for i, b in enumerate(B):
        k = b.get('key') or MUS.get('key')
        if k: b['root'] = NOTE[k]
        elif chapters: b['root'] = CYCLE[max(0, sum(1 for x in B[:i + 1] if x.get('chapter')) - 1) % len(CYCLE)]   # a new key per chapter
        else: b['root'] = [38, 33, 36, 31][i % 4]                              # no chapters: D, A, C, G (close keys, smooth moves)
    return B, t_out


# what a span of the film shows → its motion
WEIGHT = {'map': 'travel', 'document': 'pulse', 'newspaper': 'pulse', 'timeline': 'pulse', 'footage': 'pulse', 'character': 'pulse',
          'verdict': 'tension', 'compare': 'tension', 'reconstruction': 'tension', 'illustration': 'tension', 'montage': 'tension'}


def motion_for(b, scenes, i):
    if b.get('motion'): return b['motion']
    mood = b.get('mood') or MUS.get('mood')
    if mood == 'somber' or b['t1'] - b['t'] < 12: return 'still'
    if mood == 'tension': return 'tension'
    w = {}
    for s in scenes:
        m = WEIGHT.get(s['type'])
        if m: w[m] = w.get(m, 0) + min(s['t1'], b['t1']) - max(s['t0'], b['t'])
    if not w: return ['pulse', 'tension', 'travel'][i % 3]
    tot = sum(w.values()); best = max(w, key=w.get)
    if w.get('travel', 0) > .35 * tot: return 'travel'
    if w.get('tension', 0) > .3 * tot: return 'tension'
    return best


def film_sound(s): return (s['p'].get('sound') or 'bed') if s['type'] == 'footage' and s['p'].get('clip') else 'off'


def score(b, i, is_outro=False):
    ev = []
    def E(t, inst, p, d, vel, pan=0, g=.5, **kw):
        if d > .05: ev.append(dict(t=t, inst=inst, pitch=int(p), dur=d, vel=vel, pan=pan, gain=g, **kw))
    root, t0, t1 = b['root'], b['t'], b['t1']
    if is_outro:                                                               # closing: i – VI – III – V, then the tonic held
        te = next((e['t'] for e in EV if e['k'] == 'end' and e['t'] >= t0), t1 - min(4, (t1 - t0) * .3)); seg = max(.8, (te - t0) / 4)
        for j, (o, q) in enumerate([(0, 'm'), (8, 'M'), (3, 'M'), (7, 'M')]):
            s, r = t0 + j * seg, root + o; tri = [r, r + (3 if q == 'm' else 4), r + 7]
            E(s, 'contrabass', r if r <= 45 else r - 12, seg + .4, .3, -.2, .3, attack=1.0); E(s, 'cellos', tri[2] if tri[2] < 55 else tri[2] - 12, seg + .4, .28, -.05, .24, attack=1.0)
            E(s, 'violas', tri[1] + 12, seg + .4, .24, .15, .18, attack=1.2); E(s, 'violins', tri[0] + 24, seg + .4, .2, .3, .11, attack=1.4); E(s + .05, 'harp', r + 12, 2.4, .34, -.2, .2)
        E(te, 'contrabass', root, max(.5, t1 - te), .3, 0, .3, attack=.8); E(te, 'cellos', root + 7, max(.5, t1 - te), .24, .1, .2, attack=1.0); E(te + .1, 'vibraphone', root + 36, 3.0, .34, 0, .18)
        return ev
    scenes = [s for s in SCN if s['t1'] > t0 + .01 and s['t0'] < t1 - .01]
    ch = next((s for s in scenes if s['type'] == 'chapter' and abs(s['t0'] - t0) < .5), None)
    if ch: E(ch['t0'] + .2, 'vibraphone_bowed', root + 36, 2.0, .38, 0, .22); E(ch['t0'] + .15, 'timpani', root if root >= 36 else root + 12, 1.8, .3, 0, .3)
    if b.get('cold'):                                                          # cold open: one low note under the first words
        E(.6, 'contrabass', root, max(.5, t1 + 1.0), .34, -.2, .34, attack=1.5); return ev
    end = next((s for s in scenes if s['type'] in ('connections', 'resolution') and s['t0'] > t0 + 5), None)
    b0, b1 = (ch['t1'] if ch else t0), (end['t0'] if end else t1)
    if b1 - b0 > 1:
        n = max(1, round((b1 - b0) / 16)); seg = (b1 - b0) / n
        for k in range(n):
            s = b0 + k * seg; r, tri = chord_at(root, k)
            E(s, 'contrabass', r if r <= 45 else r - 12, seg + .3, .3, -.2, .3, attack=1.4)
            E(s, 'cellos', tri[2] if tri[2] < 52 else tri[2] - 12, seg + .3, .24, -.05, .2, attack=1.6)
            E(s, 'violas', tri[1] + 12, seg + .3, .2, .2, .13, attack=1.8)
        harm = lambda t: chord_at(root, min(n - 1, max(0, int((t - b0) / seg))))
        rest = [(s['t0'], s['t1']) for s in scenes if s['type'] in ('typography', 'verdict') or film_sound(s) == 'full']
        resting = lambda t: any(a - .2 <= t < z - .3 for a, z in rest)
        mo = b['motion']
        if mo == 'pulse':
            for j, t in enumerate(np.arange(b0 + .2, b1 - .3, .75)):
                if resting(t): continue
                r, tri = harm(t); fig = [tri[0] + 12, tri[2] + 12, tri[1] + 12, tri[2] + 12]
                E(float(t), 'cellos_pizz' if j % 4 == 0 else 'violas_pizz', fig[j % 4], .4, .34 + .1 * (j % 4 == 0), .2, .3)
        elif mo == 'tension':
            for j, t in enumerate(np.arange(b0 + .2, b1 - .3, .36)):
                if resting(t): continue
                r, tri = harm(t); p = r + 12 if r + 12 <= 50 else r
                E(float(t), 'cellos_spic', [p, p, p + 12, p][j % 4], .25, .26 + .08 * (j % 4 == 0), -.1, .22)
        elif mo == 'travel':
            for j, t in enumerate(np.arange(b0 + .3, b1 - .3, .62)):
                if resting(t): continue
                r, tri = harm(t); fig = [tri[0] + 12, tri[2] + 12, tri[1] + 24, tri[2] + 12]
                E(float(t), 'harp', fig[j % 4], 2.0, .3, -.25 + .15 * (j % 4), .16)
        else:                                                                  # still: a harp note at each new chord, nothing else moves
            for k in range(n): r, tri = chord_at(root, k); E(b0 + k * seg + .4, 'harp', tri[0] + 24, 3.0, .28, 0, .14)
        for s in scenes:                                                       # scene colour
            if s is end or s['t0'] < b0 - .01: continue
            r, tri = harm(max(b0, s['t0'])); d = s['t1'] - s['t0']
            if s['type'] in ('document', 'newspaper') and d > 2.5 and mo != 'still':
                E(s['t0'] + .3, 'violins_trem', tri[2] + 36 if tri[2] + 36 <= 84 else tri[2] + 24, d - .5, .17, .35, .08, attack=1.5)
            elif s['type'] == 'map' and mo not in ('travel', 'still') and d > 3:
                for j, t in enumerate(np.arange(s['t0'] + .3, s['t1'] - .4, .55)): E(float(t), 'harp', [tri[0] + 12, tri[2] + 12, tri[1] + 24, tri[2] + 12][j % 4], 2.0, .3, -.25 + .15 * (j % 4), .13)
            elif s['type'] == 'character':
                E(s['t0'] + .1, 'harp', tri[0] + 24, 2.5, .34, 0, .18)
            elif s['type'] == 'compare':
                for j, t in enumerate(np.arange(s['t0'] + .4, s['t1'] - .8, 2.2)): E(float(t), 'violas', tri[2] + 12 if j % 2 == 0 else tri[2] + 13, 2.0, .24, .25 * (1 if j % 2 else -1), .14, attack=.5)
    if end:                                                                    # closing board: four slow chords, harp when the red thread lands
        e0, e1 = end['t0'] + .3, min(end['t1'], t1); seg = (e1 - e0) / 4
        for j in range(4):
            s = e0 + j * seg; r, tri = chord_at(root, j)
            E(s, 'cellos', r + 12 if r < 36 else r, seg + .3, .28, -.15, .24, attack=.9); E(s, 'violas', tri[1] + 12, seg + .3, .24, .1, .18, attack=.9)
            E(s, 'violins', tri[2] + 24, seg + .3, .18, .3, .1, attack=1.1); E(s + .05, 'harp', r + 12, 2.2, .32, -.2, .18)
        tr = next((e['t'] for e in EV if e['k'] == 'thread_red' and e0 - .3 <= e['t'] < e1), None)
        if tr is not None:
            r, tri = chord_at(root, 0)
            for j, p in enumerate([tri[0] + 12, tri[2] + 12, tri[0] + 24, tri[1] + 24, tri[2] + 24]): E(tr + .3 * j, 'harp', p, 3.0, .32, -.3 + .15 * j, .18)
    return ev


# ── gain curves ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
def smooth(g, s=.3): n = max(1, int(s * SR)); return uniform_filter1d(uniform_filter1d(g, n), n).astype(np.float32)
speech = np.zeros(N, np.float32)
for t, e in VO.values(): speech[int(t * SR):int(e * SR)] = 1
speech = smooth(speech)
duck = 1 - .6 * speech                                                         # −8 dB under the voice
quiet = np.ones(N, np.float32)                                                 # deliberate silences
for e in EV:
    if e['k'] == 'verdict': a, z = int(max(0, e['t'] - 1.6) * SR), int(min(DUR, e['t'] + 2.8) * SR); quiet[a:z] = 0
for a, z in MUS.get('silence', []): quiet[int(a * SR):int(z * SR)] = 0
for s in SCN:
    if film_sound(s) == 'full': quiet[int(s['t0'] * SR):int(s['t1'] * SR)] = np.minimum(quiet[int(s['t0'] * SR):int(s['t1'] * SR)], .3)
quiet = smooth(quiet, .5)
level = float(MUS.get('level', 1.0)) * (0 if MUS.get('off') else 1)

# ── archive film: its own sound, cut with its shots ────────────────────────────────────────────────────────────────────────────
film = np.zeros((N, 2), np.float32); filmmask = np.zeros(N, np.float32); CLIPS = {}
for s in SCN:
    mode = film_sound(s)
    if mode == 'off': continue
    p = s['p']; cdir = os.path.join(D, 'assets', 'clips', p['clip'])
    C = CLIPS.setdefault(p['clip'], json.load(open(os.path.join(cdir, 'clip.json'), encoding='utf-8'))); fps = C['fps']; t = 0.0
    for j, sh in enumerate(p['shots']):
        m = C['shots'][sh['shot']]; n0 = max(1, round((sh.get('a') or 0) * fps) + 1); n1 = min(m['n'], round(sh['b'] * fps) if sh.get('b') is not None else m['n'])
        if j == len(p['shots']) - 1 and (p.get('freeze') or {}).get('frame'): n1 = min(n1, p['freeze']['frame'])
        d = (n1 - n0 + 1) / fps
        if m.get('wav'):
            x, sr = sf.read(os.path.join(cdir, m['wav']), dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
            if sr != SR: x = soxr.resample(x, sr, SR).astype(np.float32)
            x = x[int((n0 - 1) / fps * SR):int(n1 / fps * SR)].copy()
            act = np.abs(x) > .005; rms = np.sqrt(np.mean(x[act] ** 2)) if act.any() else 0
            if rms > 0:
                x *= (.085 if mode == 'full' else .05) / rms; f = min(len(x) // 4, int(.04 * SR)); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
                a0 = s['t0'] + t; add(film, x, a0, 1.0, 0); filmmask[int(a0 * SR):int(a0 * SR) + len(x)] = 1
        t += d
film *= (1 - .7 * speech)[:, None]                                             # 'bed': about −26 dB alone, −36 dB under the narration
fm = smooth(filmmask, .4)                                                      # where real sound plays, the score steps back 5 dB


out = np.zeros((N, 2), np.float32); notes = 0
B, t_out = sections()
for i, b in enumerate(B): b['motion'] = motion_for(b, [s for s in SCN if s['t1'] > b['t'] and s['t0'] < b['t1']], i)
plan = [(b, i, False) for i, b in enumerate(B)]
if t_out is not None: plan.append(({'t': t_out, 't1': DUR, 'root': B[0]['root']}, len(B), True))
elif DUR > 25:                                                                 # no closing board: the last bars resolve to the tonic
    plan.append(({'t': max(B[-1]['t'] + 4, DUR - min(10, DUR * .15)), 't1': DUR, 'root': B[-1]['root']}, len(B), True))
    B[-1]['t1'] = plan[-1][0]['t']
hits = []                                                                      # the verdict timpani: outside the silence
for b, i, o in plan:
    ev = score(b, i, o); notes += len(ev)
    hits += [dict(t=e['t'], inst='timpani', pitch=(b['root'] if b['root'] >= 36 else b['root'] + 12), dur=2.2, vel=.46, pan=0, gain=.42) for e in EV if e['k'] == 'verdict' and b['t'] <= e['t'] < b['t1'] and not o]
    if not ev or level <= 0: continue
    c0 = max(0.0, b['t'] - .1); cd = min(DUR, b['t1'] + 8) - c0
    for e in ev: e['t'] -= c0
    m = S.render(ev, dur=cd + .5, master=False)[:int(cd * SR)]; m = S.room(m, size=.55, mix=.22)
    i0 = int(c0 * SR); L = min(len(m), N - i0)
    out[i0:i0 + L] += m[:L] * 4.0 * level * (duck * quiet * (1 - .45 * fm))[i0:i0 + L, None]
    print(f'  {"outro" if o else "§" + str(i + 1):>6}  {b["t"]:7.1f}–{b["t1"]:7.1f}s  key {b["root"]}  {"" if o else b["motion"]:8} {len(ev)} notes', flush=True); del m; gc.collect()
if hits and level > 0:
    for h in hits:
        m = S.render([dict(h, t=.02)], dur=4, master=False); m = S.room(m, size=.6, mix=.25); add(out, m.mean(1) if m.ndim == 2 else m, h['t'] - .02, 4.0 * level, 0)

# ── narration ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def load_vo(path):
    x, sr = sf.read(path, dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
    return soxr.resample(x, sr, SR).astype(np.float32) if sr != SR else x
voc = np.zeros((N, 2), np.float32); vf = F.get('vo_file')
if vf:
    path = os.path.join(D, vf if isinstance(vf, str) else 'audio/vo/vo.wav'); x = load_vo(path)
    x = x / (np.sqrt(np.mean(x[np.abs(x) > .01] ** 2)) + 1e-9) * .11; add(voc, x, float(F.get('start', 0)), 1.0, 0)
else:
    for lid, (t, e) in VO.items():
        p = next((os.path.join(D, 'audio', 'vo', lid + ext) for ext in ('.wav', '.flac', '.mp3') if os.path.exists(os.path.join(D, 'audio', 'vo', lid + ext))), None)
        if not p: print('  ! no voice file for', lid); continue
        x = load_vo(p); x = x / (np.sqrt(np.mean(x[np.abs(x) > .01] ** 2)) + 1e-9) * .11; add(voc, x, t, 1.0, 0)

# ── foley + room ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
has_sound = {s['id'] for s in SCN if film_sound(s) != 'off' and CLIPS.get(s['p']['clip'], {}).get('sound')}
ev = [e for e in EV if not (e['k'] == 'projector' and e.get('scene') in has_sound)]
fx = np.zeros((N, 2), np.float32); place(fx, ev, gain=.85)
room = (ambience('room', DUR)[:N] * .010).astype(np.float32)
for s in SCN:
    kind = s['p'].get('ambience')
    if kind in ('sea', 'court', 'yard', 'workshop'):
        a, z = int(s['t0'] * SR), min(N, int(s['t1'] * SR)); bed = ambience(kind, (z - a) / SR)[:z - a] * (.012 if kind in ('sea', 'yard') else .010)
        f = min((z - a) // 3, int(.8 * SR)); bed[:f] *= np.linspace(0, 1, f); bed[-f:] *= np.linspace(1, 0, f); room[a:z] = room[a:z] * .3 + bed
room *= 1 - .8 * fm                                           # the film's own room replaces ours
fx += np.stack([room, np.roll(room, 240)], 1); del room
fx *= .9 * (1 - .45 * speech)[:, None]


def keep_under(x, margin):   # per sentence: whatever x is, it sits at least `margin` dB under that sentence of narration
    g = np.ones(N, np.float32); vm = voc[:, 0]
    for t, e in VO.values():
        a, z = int(t * SR), min(N, int(e * SR))
        if z - a < SR // 2: continue
        v, l = np.sqrt(np.mean(vm[a:z] ** 2)), np.sqrt(np.mean(x[a:z, 0] ** 2))
        if l > 1e-6 and 20 * np.log10(l / (v + 1e-9)) > -margin: g[max(0, a - SR // 4):z + SR // 4] = (v / l) * db(-margin)
    x *= smooth(g, .3)[:, None]


for x in (out, fx, film): keep_under(x, 13)                                    # in place (long films: no copies)
STEMS = '--stems' in sys.argv
if STEMS:
    os.makedirs(os.path.join(D, 'out/stems'), exist_ok=True)
    for nm, x in (('score', out), ('film', film), ('foley', fx)): sf.write(os.path.join(D, f'out/stems/{nm}.wav'), x, SR, subtype='FLOAT')
out += fx + film; del fx, film; gc.collect()

if STEMS: sf.write(os.path.join(D, 'out/stems/voice.wav'), voc, SR, subtype='FLOAT')
out += voc; del voc; gc.collect()
fo = int(min(F.get('fade_out', 1.2), DUR / 4) * SR); out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]


def tp_limit(x, ceil):   # 4× oversampled true-peak limiter (gain only ever reduced)
    up = resample_poly(x, 4, 1); n = int(.004 * SR * 4)
    gg = np.minimum(1, ceil / np.maximum(maximum_filter1d(np.abs(up), 2 * n + 1), 1e-9)); gg = uniform_filter1d(minimum_filter1d(gg, 2 * n + 1), n)
    return resample_poly(up * gg, 1, 4)[:len(x)]


Bk, O = 60 * SR, SR                                                            # limit in 60 s blocks with a 1 s overlap
res = np.zeros_like(out)
for s in range(0, N, Bk):
    a, b = max(0, s - O), min(N, s + Bk + O)
    for c in range(2):
        y = tp_limit(limit(out[a:b, c].astype(np.float64), .5), .45)
        res[s:min(N, s + Bk), c] = y[s - a:s - a + min(Bk, N - s)]
os.makedirs(os.path.join(D, 'out'), exist_ok=True)
sf.write(os.path.join(D, 'out/mix.wav'), res, SR)
print('mix', res.shape, 'peak', round(float(np.abs(res).max()), 3), '· score notes', notes, '· foley events', len(ev), '· film-sound scenes', len(has_sound))
