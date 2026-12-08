#!/usr/bin/env python3
"""Rasheed History · asset preparation (crop, rotate, grade, resize) → assets/<id>.jpg + assets/manifest.json

    python -I tools/prep.py [--raw ../raw] [--only id,id]

Reads assets.json (one entry per asset, story-specific) and writes graded, display-ready files.
Every asset gets the channel's single grade, so archive material from different sources reads as one film:

  photo / plate     luminance → per-asset percentile stretch → gentle S-curve → duotone  BLACK → PHOTO_WHITE
  document / paper  luminance → stretch (keeps paper) → duotone INK → HISTORICAL PAPER (#E8DFCA)

Colourised copies are never accepted: the grade throws colour away. The manifest records, for every asset,
how many source pixels sit behind one output pixel ("src_per_px"), its provenance status and its source tag,
so the page and the QC tools can refuse over-enlargement and unlabelled material.
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # demo/
TOK = json.load(open(os.path.join(HERE, 'engine', 'tokens.json'), encoding='utf-8'))
def hx(s): s = s.lstrip('#'); return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)

GRADES = {
    'photo':     dict(lo=0.6, hi=99.6, s=0.22, a=hx(TOK['grade']['photo_black']), b=hx(TOK['grade']['photo_white'])),
    'plate':     dict(lo=0.8, hi=99.4, s=0.18, a=hx(TOK['grade']['photo_black']), b=hx(TOK['grade']['photo_white'])),
    'document':  dict(lo=0.5, hi=97.5, s=0.10, a=hx(TOK['grade']['ink']), b=hx(TOK['color']['paper'])),
    'newspaper': dict(lo=0.5, hi=96.5, s=0.12, a=hx(TOK['grade']['ink']), b=hx(TOK['color']['paper'])),
}
STATUS = {'authentic', 'illustrative', 'reconstruction', 'modern'}


def grade(im, kind):
    g = GRADES[kind]
    L = np.asarray(im.convert('L'), np.float32) / 255.0
    lo, hi = np.percentile(L, [g['lo'], g['hi']])
    x = np.clip((L - lo) / max(hi - lo, 1e-3), 0, 1)
    x = x + g['s'] * (x - 0.5) * (1 - np.abs(2 * x - 1)) * 2            # S-curve, keeps black and white points
    x = np.clip(x, 0, 1)[..., None]
    rgb = g['a'] + (g['b'] - g['a']) * x
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); ap.add_argument('--raw', default=os.path.join(HERE, '..', 'raw')); ap.add_argument('--only', default='')
    a = ap.parse_args()
    spec = json.load(open(os.path.join(HERE, 'assets.json'), encoding='utf-8'))
    out_dir = os.path.join(HERE, 'assets'); os.makedirs(out_dir, exist_ok=True)
    man_path = os.path.join(out_dir, 'manifest.json')
    man = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {}
    only = set(filter(None, a.only.split(',')))
    errors = 0
    for aid, s in spec.items():
        if aid.startswith('_') or (only and aid not in only): continue
        if s.get('status') not in STATUS:
            print(f'✗ {aid}: status must be one of {sorted(STATUS)}'); errors += 1; continue
        if not s.get('tag'):
            print(f'✗ {aid}: every asset needs an on-screen source tag'); errors += 1; continue
        src = os.path.join(a.raw, s['src'])
        if not os.path.exists(src): print(f'✗ {aid}: missing {src}'); errors += 1; continue
        im = Image.open(src); im.load()
        if s.get('rot'): im = im.rotate(s['rot'], expand=True, resample=Image.BICUBIC)
        if s.get('crop'): im = im.crop(tuple(s['crop']))
        sw, sh = im.size
        kind = s.get('kind', 'photo')
        if kind in GRADES: im = grade(im, kind)
        else: im = im.convert('RGB')
        mx = s.get('max', 2400); k = min(1.0, mx / max(sw, sh))          # never upscale in prep
        if k < 1: im = im.resize((round(sw * k), round(sh * k)), Image.LANCZOS)
        if kind in ('photo', 'plate'): im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=35, threshold=2))
        im.save(os.path.join(out_dir, aid + '.jpg'), quality=90, subsampling=0)
        man[aid] = {'file': f'assets/{aid}.jpg', 'w': im.width, 'h': im.height, 'src_w': sw, 'src_h': sh,
                    'src_per_px': round(1 / k, 4), 'kind': kind, 'status': s['status'], 'tag': s['tag'],
                    'source': s.get('source', ''), 'crop': s.get('crop'), 'rot': s.get('rot', 0), 'max_scale': s.get('max_scale', TOK['qc']['max_upscale'].get(kind, 1.5))}
        print(f'✓ {aid:14s} {sw}x{sh} → {im.width}x{im.height}  {kind:9s} {s["status"]}')
    json.dump(man, open(man_path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
