"""find a phrase in an IA djvu.xml: prints leaf index, page file and the phrase's word boxes (raw scan pixels) -> used for highlight boxes."""
import re, sys, json, html
sys.stdout.reconfigure(encoding='utf-8')
X = open(sys.argv[1], encoding='utf-8', errors='replace').read()
pages = re.findall(r'<OBJECT[^>]*usemap="([^"]+)"[^>]*>(.*?)</OBJECT>', X, re.S)
norm = lambda s: re.sub(r'[^a-z0-9$]', '', s.lower())
for phrase in sys.argv[2:]:
    q = [norm(w) for w in phrase.split()]; found = 0
    for i, (name, body) in enumerate(pages):
        W = [(html.unescape(t), list(map(int, c.split(',')[:4]))) for c, t in re.findall(r'<WORD coords="([^"]+)"[^>]*>([^<]*)</WORD>', body)]
        n = [norm(w) for w, _ in W]
        for j in range(len(n) - len(q) + 1):
            if all(q[k] in n[j + k] or n[j + k] in q[k] and len(n[j+k]) > 2 for k in range(len(q))):
                bx = [c for _, c in W[j:j + len(q)]]
                rows = []
                for b in bx:
                    if rows and abs(b[1] - rows[-1][-1][1]) < 25: rows[-1].append(b)
                    else: rows.append([b])
                boxes = [[min(b[0] for b in r), min(b[3] for b in r), max(b[2] for b in r), max(b[1] for b in r)] for r in rows]
                print(f'{phrase!r}: leaf {name[-9:-5]} boxes {json.dumps(boxes)}  ctx: ' + ' '.join(w for w, _ in W[max(0, j - 3):j + len(q) + 3])); found += 1
    if not found: print(f'{phrase!r}: not found')

