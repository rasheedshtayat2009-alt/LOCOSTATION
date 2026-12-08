// Adapted from Lemo-Opuscar's core/render/still.mjs (MIT): render stills for review and style frames.
// node demo/render/still.mjs <dir-relative-to-render-root> <t> [<t> ...] [--out dir] [--size WxH] [--prefix p]
import fs from 'fs'; import path from 'path';
import { openDemo, closeServer, requireDemo, takeSize } from './page.mjs';
const args = process.argv.slice(2);
const take = k => { const i = args.indexOf(k); return i >= 0 ? args.splice(i, 2)[1] : null; };
const { w, h } = takeSize(args), out = take('--out'), q = take('--q') || '', prefix = take('--prefix') || 't_';
const [dir, ...times] = args;
requireDemo(dir);
if (!times.length) { console.error('usage: node still.mjs <dir> <t> [<t> ...] [--out dir] [--size WxH]'); process.exit(2); }
const outDir = out || path.join(dir, 'stills'); fs.mkdirSync(outDir, { recursive: true });
const { browser, page } = await openDemo(dir, { w, h, q, warnings: true });
for (const ts of times) {
  const t0 = Date.now();
  await page.evaluate(t => window.render(t), parseFloat(ts));
  const f = path.join(outDir, `${prefix}${ts}.jpg`);
  await page.screenshot({ path: f, type: 'jpeg', quality: 95 }); console.log(f, Date.now() - t0 + 'ms');
}
await browser.close(); closeServer();
