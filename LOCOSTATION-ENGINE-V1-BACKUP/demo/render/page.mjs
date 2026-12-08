// Adapted from Lemo-Opuscar's core/render/page.mjs (MIT): opens a demo page and waits for window.READY, failing
// loudly on a page error or a failed required load. Changed only to use the pre-installed `playwright` package
// (this environment ships a matching Chromium for `playwright`, not `playwright-core`) and to serve this project's
// own folder as the root instead of a library root.
import { chromium } from 'playwright';
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
import { serve, pageURL } from './serve.mjs';
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let srv = null;
export async function server() { if (!srv) srv = await serve(ROOT); return srv; }
export function requireDemo(dir) {
  if (!dir || dir.startsWith('--')) { console.error('usage: <demo> is the folder that holds index.html'); process.exit(2); }
  if (!fs.existsSync(path.join(dir, 'index.html'))) { console.error(`no index.html in "${dir}"`); process.exit(2); }
}
export function takeSize(args) {
  const i = args.indexOf('--size'); if (i < 0) return { w: 1920, h: 1080 };
  const v = args.splice(i, 2)[1] || '', m = /^(\d+)x(\d+)$/.exec(v), w = m && +m[1], h = m && +m[2];
  if (!m || [w, h].some(n => n < 16 || n > 8192 || n % 2)) { console.error(`bad --size "${v}": use WxH, even numbers`); process.exit(2); }
  return { w, h };
}
const warned = new Set();
const FATAL = new Set(['script', 'document']);
let quitting = false; const browsers = new Set();
async function quit() {
  if (quitting) return new Promise(() => {}); quitting = true;
  process.on('unhandledRejection', () => {}); process.on('uncaughtException', () => {});
  await Promise.race([Promise.all([...browsers].map(b => b.close().catch(() => {}))), new Promise(r => setTimeout(r, 5000))]);
  closeServer(); process.exit(1);
}
export async function openDemo(dir, { w = 1920, h = 1080, q = '', warnings = false } = {}) {
  requireDemo(dir);
  const { port } = await server();
  const browser = await chromium.launch({ args: ['--font-render-hinting=none', '--force-color-profile=srgb'] });
  browsers.add(browser);
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const log = []; const note = s => { log.push(s); if (log.length > 8) log.shift(); console.error(s); };
  page.on('console', m => { const t = m.text(); if (m.type() === 'error' && /^Failed to load resource/.test(t)) return;
    if (m.type() === 'error' || (warnings && m.type() === 'warning')) note('[page] ' + t.slice(0, 300)); });
  page.on('pageerror', e => { console.error('[pageerror]', e.message); quit(); });
  page.on('response', r => {
    if (r.status() < 400) return;
    const u = r.url(), p = new URL(u).pathname, type = r.request().resourceType();
    if (p === '/favicon.ico') return;
    if (FATAL.has(type)) { if (quitting) return; note(`[page] ${r.status()} ${u}`); console.error(`the page needs ${p} but the server answered ${r.status()}`); quit(); return; }
    if (warned.has(u)) return; warned.add(u);
    note(`[page] optional file missing: ${u} (${r.status()})`);
  });
  page.on('requestfailed', r => { if (!/favicon/.test(r.url()) && r.failure()?.errorText !== 'net::ERR_ABORTED') note(`[page] request failed ${r.url()} (${r.failure()?.errorText})`); });
  try { await page.goto(pageURL(ROOT, port, dir) + (q ? '?' + q : '')); }
  catch (e) { if (quitting) await quit(); console.error(`the page didn't load: ${e.message.split('\n')[0]}`); await quit(); }
  const hint = setTimeout(() => { console.error(`still waiting for window.READY after 20 s.\n` + (log.length ? '  problems:\n    ' + log.join('\n    ') : '')); }, 20000);
  const t0 = Date.now();
  try { await page.waitForFunction(() => window.READY === true, null, { timeout: 180000 }); }
  catch (e) { if (quitting) await quit(); console.error(`window.READY never became true (${((Date.now() - t0) / 1000).toFixed(0)}s): ${e.message.split('\n')[0]}`); await quit(); }
  finally { clearTimeout(hint); }
  return { browser, page };
}
export function closeServer() { if (srv) srv.server.close(); }
