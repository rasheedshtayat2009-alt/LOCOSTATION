// Adapted and simplified from Lemo-Opuscar's core/render/video.mjs (MIT) for a single short silent demo: one worker
// is plenty at this length. JPEG screenshots are piped straight to ffmpeg's libx264 encoder.
// node demo/render/video.mjs <dir> --fps 24 --out <file> [--size WxH]
import fs from 'fs'; import path from 'path'; import { spawn } from 'child_process';
import { openDemo, closeServer, requireDemo, takeSize } from './page.mjs';
const args = process.argv.slice(2), { w: W, h: H } = takeSize(args), opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const dir = args[0]; requireDemo(dir);
const FPS = +opt('--fps', 24);
const out = path.resolve(opt('--out', path.join(dir, 'out', 'video.mp4')));
fs.mkdirSync(path.dirname(out), { recursive: true });
const { browser, page } = await openDemo(dir, { w: W, h: H });
const DUR = await page.evaluate(() => window.DUR);
if (!(DUR > 0)) { console.error(`window.DUR must be a positive number of seconds (got ${DUR})`); process.exit(1); }
const TOTAL = Math.round(DUR * FPS), t0 = Date.now();
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
let dead = null; let done; const closed = new Promise(r => { done = r; });
ff.on('close', code => done(code)); ff.on('error', e => { dead = e.message; done(-1); });
for (let f = 0; f < TOTAL && !dead; f++) {
  await page.evaluate(t => window.render(t), f / FPS);
  const buf = await page.screenshot({ type: 'jpeg', quality: 96 });
  if (!ff.stdin.write(buf)) await Promise.race([new Promise(r => ff.stdin.once('drain', r)), closed]);
  if (f % 48 === 0) console.log(`frame ${f}/${TOTAL}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
ff.stdin.end(); const code = await closed; await browser.close(); closeServer();
if (dead || code !== 0) { console.error(`ffmpeg failed: ${dead || 'exit code ' + code}`); process.exit(1); }
console.log('done', out, TOTAL, 'frames', ((Date.now() - t0) / 1000).toFixed(0) + 's');
