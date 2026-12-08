"""find phrases in a Windows-OCR json (tools/winocr.ps1) → word boxes per line: python -I ocrfind.py ocr/x.json "phrase" ..."""
import sys, json, re
sys.stdout.reconfigure(encoding='utf-8')
L = json.load(open(sys.argv[1], encoding='utf-8-sig'))
W = [(w[0], w[1:5], li) for li, l in enumerate(L) for w in l]
n = lambda s: re.sub(r'[^a-z0-9$]', '', s.lower())
if len(sys.argv) == 2:
    for l in L: print(' '.join(w[0] for w in l), '|', [min(w[1] for w in l), min(w[2] for w in l), max(w[3] for w in l), max(w[4] for w in l)])
for ph in sys.argv[2:]:
    q = [n(x) for x in ph.split() if n(x)]; hit = 0
    for j in range(len(W) - len(q) + 1):
        if all(n(W[j + k][0]) == q[k] or (len(q[k]) > 3 and q[k] in n(W[j + k][0])) for k in range(len(q))):
            rows = {}
            for w, b, li in W[j:j + len(q)]: rows.setdefault(li, []).append(b)
            print(repr(ph), [[min(b[0] for b in r), min(b[1] for b in r), max(b[2] for b in r), max(b[3] for b in r)] for r in rows.values()]); hit += 1
    if not hit: print(repr(ph), 'NOT FOUND')
