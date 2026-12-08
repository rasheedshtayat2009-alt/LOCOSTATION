#!/usr/bin/env python3
"""Rasheed History · asset and licence validation. Run before every render; exit 1 stops the build.

    python -I tools/validate_assets.py [--demo .]

Checks
  sources   every asset in assets.json resolves to a record in SOURCES.jsonl (record 'input' is a prefix of the asset's 'source')
  licence   record licence is on the allowlist: Public domain / PD mark / CC0 / CC BY n.n. Refused: any SA, NC or ND term,
            'no known restrictions' without a stated public-domain basis, colourised copies, unknown / empty licence
  basis     a 'Public domain' record must say why (a date, a 'Basis:' note, or a Commons PD record)
  credit    every CC BY asset carries the licence in its on-screen tag, and every used record has a [name] line in CREDITS.md
  status    status is one of authentic | illustrative | reconstruction | modern; generated imagery is never 'authentic'
            (an asset flagged generated:true must be status reconstruction and must not be a document or newspaper)
  files     raw file exists; prepared assets/<id>.jpg exists and is in assets/manifest.json
  fonts     every font file in fonts/ is covered by an OFL licence text shipped beside it
"""
import argparse, json, os, re, sys

ALLOW = re.compile(r'^(public domain|pd(-[a-z0-9-]+)?|public domain mark( 1\.0)?|cc0( 1\.0)?|cc by \d\.\d)$', re.I)
REFUSE = re.compile(r'(\bsa\b|share ?alike|\bnc\b|non-?commercial|\bnd\b|no ?deriv|no known (copyright )?restrictions|coloui?ri[sz]ed)', re.I)
STATUS = {'authentic', 'illustrative', 'reconstruction', 'modern'}
FONT_OFL = {'CourierPrime': 'OFL-CourierPrime.txt', 'Newsreader': 'OFL-Newsreader.txt', 'Oswald': 'OFL-Oswald.txt', 'Plex': 'OFL-Plex.txt'}


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(); ap.add_argument('--demo', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); a = ap.parse_args()
    D = a.demo; RAW = os.path.join(D, '..', 'raw'); bad, warn = [], []
    A = {k: v for k, v in json.load(open(os.path.join(D, 'assets.json'), encoding='utf-8')).items() if not k.startswith('_')}
    R = [json.loads(l) for l in open(os.path.join(D, 'SOURCES.jsonl'), encoding='utf-8') if l.strip()]
    man = json.load(open(os.path.join(D, 'assets', 'manifest.json'), encoding='utf-8'))
    credits = open(os.path.join(D, 'CREDITS.md'), encoding='utf-8').read() if os.path.exists(os.path.join(D, 'CREDITS.md')) else ''
    if not credits: bad.append('CREDITS.md missing')
    used = set()
    # .personal-use: the producer gathered pictures from the whole web for personal use. Licence checks become warnings;
    # source record, page, status, on-screen tag and files stay mandatory. Remove the marker before any public release.
    personal = os.path.exists(os.path.join(D, '.personal-use')); lic_bad = warn if personal else bad
    for k, v in A.items():
        src = v.get('source', ''); rec = max((r for r in R if src.startswith(r['input'])), key=lambda r: len(r['input']), default=None)
        if not rec: bad.append(f'{k}: no SOURCES.jsonl record for source {src!r}'); continue
        used.add(rec['name']); lic = (rec.get('license') or '').strip()
        if not ALLOW.match(lic): lic_bad.append(f'{k}: licence {lic!r} not on the allowlist ({rec["name"]})')
        if REFUSE.search(lic) or REFUSE.search(rec.get('note', '')) and 'basis' not in rec.get('note', '').lower(): lic_bad.append(f'{k}: licence/notes contain a refused term ({rec["name"]})')
        if lic.lower().startswith('public domain') and not (rec.get('date') or 'basis' in rec.get('note', '').lower() or rec['input'].startswith('commons:')):
            bad.append(f'{k}: public-domain record {rec["name"]} states no basis (date or Basis: note)')
        if personal and not (rec.get('page') or rec['input'].startswith(('archive:', 'commons:'))): bad.append(f'{k}: no source page recorded ({rec["name"]})')
        if lic.upper().startswith('CC BY') and lic.upper() not in v.get('tag', '').upper(): bad.append(f'{k}: {lic} asset must carry the licence in its on-screen tag')
        st = v.get('status');
        if st not in STATUS: bad.append(f'{k}: status {st!r}')
        if v.get('generated') and (st != 'reconstruction' or v.get('kind') in ('document', 'newspaper')): bad.append(f'{k}: generated imagery may only be a labelled reconstruction, never a document')
        if not v.get('tag'): bad.append(f'{k}: no on-screen source tag text')
        if os.path.isdir(RAW) and not os.path.exists(os.path.join(RAW, v['src'])): bad.append(f'{k}: raw file {v["src"]} missing')
        if not os.path.exists(os.path.join(D, 'assets', k + '.jpg')) or k not in man: bad.append(f'{k}: not prepared (run tools/prep.py)')
    for r in R:   # every record in use must have its line in CREDITS.md, keyed by the record name in brackets: [sfa05]
        if (r['name'] in used or 'map' in r.get('used', [])) and f'[{r["name"]}]' not in credits: bad.append(f'CREDITS.md has no [{r["name"]}] line')
    for f in os.listdir(os.path.join(D, 'fonts')):
        if f.endswith(('.ttf', '.otf', '.woff2')):
            ofl = next((v for p, v in FONT_OFL.items() if f.startswith(p)), None)
            if not ofl or not os.path.exists(os.path.join(D, 'fonts', ofl)): bad.append(f'font {f}: no OFL licence text beside it')
    if not os.path.isdir(RAW): warn.append('no raw/ beside demo/: prepared assets are used as they are (re-prep needs the raw scans)')
    if personal: print(f'WARN personal-use mode: {sum(1 for w in warn if "licence" in w)} licence warnings (not cleared for public release)')
    for w in warn:
        if not (personal and 'licence' in w): print('WARN', w)
    for b in bad: print('FAIL', b)
    print(f'assets: {len(A)} · sources used: {len(used)} · {"OK" if not bad else str(len(bad)) + " failures"}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
