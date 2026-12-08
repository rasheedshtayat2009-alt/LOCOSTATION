import sys
from PIL import Image, ImageDraw
f, x0, y0, x1, y1, step, out = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]
im = Image.open(f).convert('RGB').crop((x0, y0, x1, y1)); k = min(1000 / (x1 - x0), 1000 / (y1 - y0)); t = im.resize((int((x1 - x0) * k), int((y1 - y0) * k))); d = ImageDraw.Draw(t)
for x in range((x0 // step + 1) * step, x1, step): d.line([((x - x0) * k, 0), ((x - x0) * k, t.height)], fill=(255, 0, 0)); d.text(((x - x0) * k + 2, 2), str(x), fill='red')
for y in range((y0 // step + 1) * step, y1, step): d.line([(0, (y - y0) * k), (t.width, (y - y0) * k)], fill=(255, 0, 0)); d.text((2, (y - y0) * k + 2), str(y), fill='red')
t.save(out, quality=85)
