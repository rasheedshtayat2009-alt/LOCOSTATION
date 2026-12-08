#!/usr/bin/env python3
"""Rasheed History · align a recorded voice-over to its script → audio/lines.json + audio/vo/words.json

    python -I tools/align.py --script ../vo/script.txt --asr ../vo/asr_words.json --dur 471.07

For a narrator's own single recording (not per-line TTS). The script is split into sentences, one line per sentence
(L1, L2 …, numbered through the film; "para" keeps the paragraph). Whisper's words are matched to the script's words
(difflib on normalised tokens); every script word gets the time of its matched ASR word, and words the recogniser wrote
differently (numbers as digits, names) are interpolated between their matched neighbours. Words keep the script's
spelling, so edit cues use the script ("@L12:pitezel"), whatever the recogniser heard.
lines.json: [{id, para, text, t, end}] (seconds in the recording); words.json: {id: [[word, start, end]]} relative to the line's t.
"""
import argparse, difflib, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABBR = ['H. H.', 'B. F.', 'St.', 'Mr.', 'Mrs.', 'Dr.', 'Jr.']
norm = lambda s: re.sub(r"[^a-z0-9]", '', s.lower().replace('’', "'"))


def sentences(par):
    p = par
    for i, a in enumerate(ABBR): p = p.replace(a, f'\x00{i}\x00')
    out = re.split(r'(?:(?<=[.!?])|(?<=[.!?][”"]))\s+(?=[A-Z“"])', p)   # a closing quote ends a sentence only after . ! ?
    def back(s):
        for i, a in enumerate(ABBR): s = s.replace(f'\x00{i}\x00', a)
        return s
    return [back(s).strip() for s in out if s.strip()]


def toks(word):
    """script word → tokens comparable with ASR output ('ten-thousand-dollar' → ten thousand dollar)."""
    return [t for t in (norm(x) for x in re.split(r'[-–—]', word)) if t]


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--script', required=True); ap.add_argument('--asr', required=True); ap.add_argument('--dur', type=float, required=True)
    ap.add_argument('--out', default=os.path.join(HERE, 'audio')); a = ap.parse_args()
    # paragraphs; '# N | Name' headers open a section, '!title …' is the spoken chapter title
    pars, sec, META = [], 0, []
    for blk in open(a.script, encoding='utf-8').read().split('\n\n'):
        keep = []
        for ln in blk.strip().split('\n'):
            if ln.startswith('# '): sec = int(ln[2:].split('|')[0])
            else: keep.append(ln)
        blk = '\n'.join(keep).strip()
        if blk: pars.append(blk.replace('!title ', '')); META.append((sec, blk.startswith('!title ')))
    S = []   # (para, sentence)
    for i, p in enumerate(pars): S += [(i + 1, s) for s in (sentences(p) if not META[i][1] else [p])]
    # script words, each with the sub-tokens used for matching
    SW = []  # [line_index, word, [tokens]]
    for li, (_, s) in enumerate(S):
        for w in s.split(): SW.append([li, w, toks(w)])
    flat, owner = [], []
    for wi, (_, _, tk) in enumerate(SW):
        for t in tk: flat.append(t); owner.append(wi)
    asr = json.load(open(a.asr, encoding='utf-8'))
    A = [norm(w[0]) for w in asr]
    sm = difflib.SequenceMatcher(None, flat, A, autojunk=False)
    times = [None] * len(SW)
    matched = 0
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            wi = owner[blk.a + k]; s, e = asr[blk.b + k][1], asr[blk.b + k][2]
            if times[wi] is None: times[wi] = [s, e]
            else: times[wi][1] = max(times[wi][1], e)
            matched += 1
    # interpolate the gaps between matched neighbours (proportional to characters)
    n = len(SW); i = 0
    while i < n:
        if times[i] is not None: i += 1; continue
        j = i
        while j < n and times[j] is None: j += 1
        t0 = times[i - 1][1] if i > 0 else 0.0
        t1 = times[j][0] if j < n else a.dur
        L = sum(max(1, len(SW[k][1])) for k in range(i, j)); acc = 0
        for k in range(i, j):
            c = max(1, len(SW[k][1])); s = t0 + (t1 - t0) * acc / L; acc += c; e = t0 + (t1 - t0) * acc / L
            times[k] = [round(s, 3), round(e, 3)]
        i = j
    lines, words = [], {}
    for li, (para, s) in enumerate(S):
        lid = f'L{li + 1}'; ws = [(SW[k][1], times[k]) for k in range(n) if SW[k][0] == li]
        t, end = ws[0][1][0], ws[-1][1][1]
        L = {'id': lid, 'para': para, 'sec': META[para - 1][0], 'text': s, 't': round(t, 3), 'end': round(end, 3)}
        if META[para - 1][1]: L['title'] = True
        lines.append(L)
        words[lid] = [[w, round(tt[0] - t, 3), round(tt[1] - t, 3)] for w, tt in ws]
    os.makedirs(os.path.join(a.out, 'vo'), exist_ok=True)
    json.dump(lines, open(os.path.join(a.out, 'lines.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    json.dump(words, open(os.path.join(a.out, 'vo', 'words.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'{len(lines)} lines, {n} words, {matched}/{len(flat)} tokens matched to {len(A)} ASR words '
          f'({100 * matched / max(1, len(flat)):.1f}%); speech {lines[0]["t"]:.2f} → {lines[-1]["end"]:.2f} s')
    for L in lines: print(f'{L["id"]:>4} s{L["sec"]:<2} p{L["para"]:<3} {L["t"]:7.2f}–{L["end"]:7.2f} {L["end"]-L["t"]:5.1f}s  {L["text"][:70]}')
    # script words the narrator did not say (runs of 3+ unmatched tokens), so the script can follow the recording
    hit = [False] * len(flat)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): hit[blk.a + k] = True
    i = 0
    while i < len(flat):
        if hit[i]: i += 1; continue
        j = i
        while j < len(flat) and not hit[j]: j += 1
        if j - i >= 3: print('  NOT SAID?', SW[owner[i]][0] + 1, ' '.join(flat[i:j]))
        i = j


if __name__ == '__main__':
    main()
