#!/usr/bin/env python3
# LOCOSTATION · prep.py — crop the LOC slide-mount border off a raw scan and write it into demo/assets/prepared/.
# No color grading here (the engine applies the one approved filmic grade at render time): this only removes the
# physical mount/frame that is not part of the photograph, using a content-variance scan (the mount is a near-solid
# dark band; the photograph is not), then re-encodes at full resolution.
import sys, json
from pathlib import Path
from PIL import Image
import numpy as np

RAW = Path(__file__).resolve().parents[1] / 'assets' / 'raw'
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'prepared'

def content_bbox(im, thresh=12, extra=0.03):
    # the mount's inner edge is never perfectly sharp (a faint dark fringe, a printed edge-number strip just inside
    # it), so beyond the detected content box we trim an extra fixed fraction of each dimension on every side.
    g = np.array(im.convert('L'), dtype=float)
    h, w = g.shape
    rowstd, colstd = g.std(axis=1), g.std(axis=0)
    rows, cols = np.where(rowstd > thresh)[0], np.where(colstd > thresh)[0]
    if len(rows) == 0 or len(cols) == 0:
        return (0, 0, w, h)
    ex, ey = int(w * extra), int(h * extra)
    top, bot = max(0, rows.min() + ey), min(h, rows.max() - ey)
    left, right = max(0, cols.min() + ex), min(w, cols.max() - ex)
    return (left, top, right, bot)

def prep_photo(src, out):
    im = Image.open(src).convert('RGB')
    box = content_bbox(im)
    cropped = im.crop(box)
    out.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(out, quality=94)
    return cropped.size

def prep_passthrough(src, out):
    im = Image.open(src).convert('RGB')
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=95)
    return im.size

if __name__ == '__main__':
    results = {}
    photos_dir = RAW / 'photos'
    for f in sorted(photos_dir.glob('*.jpg')):
        out = OUT / 'photos' / f.name
        size = prep_photo(f, out)
        results[f.stem] = {'file': f'assets/prepared/photos/{f.name}', 'size': size, 'kind': 'photo'}
        print(f'{f.name}: cropped to {size}')
    drawings_dir = RAW / 'drawings'
    for f in sorted(drawings_dir.glob('*')):
        if not f.is_file():
            continue
        out = OUT / 'drawings' / f.name
        size = prep_passthrough(f, out)
        results[f.stem] = {'file': f'assets/prepared/drawings/{f.name}', 'size': size, 'kind': 'document'}
        print(f'{f.name}: passthrough {size}')
    (OUT / 'prep_report.json').write_text(json.dumps(results, indent=2))
    print('wrote', OUT / 'prep_report.json')
