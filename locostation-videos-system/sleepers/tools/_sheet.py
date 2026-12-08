from PIL import Image, ImageDraw
import sys
fs = sys.argv[1:]; th = []
for f in fs:
    im = Image.open(f).convert('RGB'); print(f, im.size); t = im.copy(); t.thumbnail((600, 600)); th.append((f, t))
s = Image.new('RGB', (600 * len(th), 640), 'white'); d = ImageDraw.Draw(s)
for i, (f, t) in enumerate(th): s.paste(t, (i * 600, 30)); d.text((i * 600 + 5, 5), f, fill='red')
s.save('sheet.jpg', quality=85)
