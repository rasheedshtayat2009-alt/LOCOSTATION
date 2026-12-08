#!/usr/bin/env python3
"""Rasheed History · highlight check: every 'hl' mark of every document scene drawn on its scan, one strip per mark → out/hlcheck.jpg

    python -I tools/hlcheck.py [scene ...]

Each strip shows the mark's box (as the film draws it) over the scan, with a margin of page around it, so a highlight that runs
into the next word, or stops short of its own, is visible at a glance. Boxes are read from edit.json (raw scan pixels).
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    E = json.load(open(os.path.join(D, 'edit.json'), encoding='utf-8')); M = json.load(open(os.path.join(D, 'assets/manifest.json'), encoding='utf-8'))
    want = set(sys.argv[1:]); strips = []
    try: font = ImageFont.truetype('arial.ttf', 22)
    except OSError: font = ImageFont.load_default()
    for s in E['scenes']:
        if want and s['id'] not in want: continue
        p = s['p']; groups = [(p.get('doc'), p.get('marks', []))] + [(p.get('doc'), st.get('marks', [])) for st in p.get('strips', [])]
        if s['type'] == 'verdict': groups = [(p['doc'], st.get('marks', [])) for st in p.get('strips', [])]
        for doc, marks in groups:
            if not doc or doc not in M: continue
            m = M[doc]; im = Image.open(os.path.join(D, m['file'])).convert('RGB'); c = m.get('crop') or [0, 0]; k = 1 / (m.get('src_per_px') or 1)
            for j, mk in enumerate(marks):
                if mk.get('t') != 'hl': continue
                b = mk['box']; x0, y0, x1, y1 = [(b[0] - c[0]) * k, (b[1] - c[1]) * k, (b[2] - c[0]) * k, (b[3] - c[1]) * k]
                cx0, cy0, cx1, cy1 = max(0, x0 - 160), max(0, y0 - 40), min(im.width, x1 + 160), min(im.height, y1 + 40)
                cr = im.crop((int(cx0), int(cy0), int(cx1), int(cy1))).copy(); ov = Image.new('RGB', cr.size, (255, 255, 255)); dr = ImageDraw.Draw(ov)
                dr.rectangle([x0 - cx0, y0 - cy0, x1 - cx0, y1 - cy0], fill=(240, 190, 60))
                cr = Image.fromarray(__import__('numpy').minimum(__import__('numpy').array(cr), __import__('numpy').array(ov)))
                d2 = ImageDraw.Draw(cr); d2.line([x1 - cx0, 0, x1 - cx0, cr.height], fill=(200, 0, 0), width=1); d2.line([x0 - cx0, 0, x0 - cx0, cr.height], fill=(200, 0, 0), width=1)
                lab = Image.new('RGB', (cr.width, 30), (30, 30, 30)); ImageDraw.Draw(lab).text((6, 3), f"{s['id']} · {doc} · mark {j} · {b}", fill=(240, 240, 240), font=font)
                strip = Image.new('RGB', (cr.width, cr.height + 30)); strip.paste(lab, (0, 0)); strip.paste(cr, (0, 30)); strips.append(strip)
    if not strips: sys.exit('hlcheck: no highlight marks')
    W = max(x.width for x in strips); H = sum(x.height + 8 for x in strips)
    out = Image.new('RGB', (W, H), (60, 60, 60)); y = 0
    for x in strips: out.paste(x, (0, y)); y += x.height + 8
    sc = min(1, 1400 / W); out = out.resize((int(W * sc), int(H * sc)), Image.LANCZOS)
    os.makedirs(os.path.join(D, 'out'), exist_ok=True); out.save(os.path.join(D, 'out/hlcheck.jpg'), quality=88)
    print(f'hlcheck: {len(strips)} highlights → out/hlcheck.jpg ({out.width}x{out.height})')


if __name__ == '__main__':
    main()
