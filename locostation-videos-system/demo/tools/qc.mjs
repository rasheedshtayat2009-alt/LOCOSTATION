// Rasheed History · frame QC. Renders the film headless at a fixed step with the QC registry on (window.QC(t)) and checks:
//   collide   two readable text boxes from different ids overlapping (> 12 % of the smaller box)
//   safe      readable text outside the title-safe frame (layout.margin × 0.5 from each edge; fine-print credits marked pass are exempt)
//   contrast  WCAG ratio of text colour against its declared surface (bg) below qc.min_contrast (qc.min_contrast_large ≥ large_px)
//   small     readable text below qc.min_text_px on screen
//   upscale   an image drawn larger than its asset's cap (screen px per source px > max_scale, from the prep manifest)
//   aspect    a picture drawn with a stretched aspect (> qc.aspect_tol)
//   untagged  a non-decor image on screen whose module did not draw a source tag for it (tagged flag), or any image whose asset is
//             not 'authentic' and is not tagged (illustrative / reconstruction must always say so)
//   overflow  text wider than its declared maxW
//   recap     evidence re-shown without a tag (the resolution board) passes only if the same asset was shown tagged earlier in the film
// Overlap is measured on the true (rotated) text quads, so stacked type on the montage axis is not a false hit.
// Frames inside a transition are checked for upscale/aspect only (both scenes are partially drawn by design).
//
//   node tools/qc.mjs <demo> [--step 0.25] [--from 0] [--to DUR] [--json out/qc.json]
// Exit 0 = clean, 1 = findings, 2 = could not run.
import path from 'node:path';
import fs from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));              // demo/tools
const LIB = process.env.LIB || path.join(HERE, '..', '..', 'lib', 'lemo-opuscar');
const { openDemo, closeServer } = await import(pathToFileURL(path.join(LIB, 'core/render/page.mjs')).href);
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const dir = path.resolve(args[0] || '.'), STEP = +opt('--step', .25), FROM = +opt('--from', 0), OUT = opt('--json', path.join(dir, 'out/qc.json'));
const T = JSON.parse(fs.readFileSync(path.join(dir, 'engine/tokens.json'), 'utf8'));

const { browser, page } = await openDemo(dir, { gl: false });
let res;
try {
  res = await page.evaluate(async ({ STEP, FROM, TO, T }) => {
    if (typeof window.QC !== 'function') return { err: 'page has no window.QC' };
    const W = innerWidth, H = innerHeight, Q = T.qc, safe = T.layout.margin * .5, out = [];
    const hex = s => typeof s === 'string' && /^#[0-9a-f]{6}$/i.test(s);
    const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
    const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
    const area = b => Math.max(0, b[2] - b[0]) * Math.max(0, b[3] - b[1]);
    const inter = (a, b) => area([Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])]);
    const clip = (P, Qp) => { let out = P;   // Sutherland–Hodgman: convex P clipped by convex Qp (both clockwise or both ccw)
      const sgn = Math.sign(Qp.reduce((s, q, i) => { const r = Qp[(i + 1) % Qp.length]; return s + (q[0] * r[1] - r[0] * q[1]); }, 0)) || 1;
      for (let i = 0; i < Qp.length && out.length; i++) { const A = Qp[i], B = Qp[(i + 1) % Qp.length], inside = p => sgn * ((B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0])) >= 0;
        const inp = out; out = [];
        for (let j = 0; j < inp.length; j++) { const P1 = inp[j], P0 = inp[(j + inp.length - 1) % inp.length], i1 = inside(P1), i0 = inside(P0);
          const X_ = () => { const dx = P1[0] - P0[0], dy = P1[1] - P0[1], ex = B[0] - A[0], ey = B[1] - A[1], d = dx * ey - dy * ex; const t = ((A[0] - P0[0]) * ey - (A[1] - P0[1]) * ex) / (d || 1e-9); return [P0[0] + t * dx, P0[1] + t * dy]; };
          if (i1) { if (!i0) out.push(X_()); out.push(P1); } else if (i0) out.push(X_()); } }
      return out; };
    const parea = P => Math.abs(P.reduce((s, q, i) => { const r = P[(i + 1) % P.length]; return s + (q[0] * r[1] - r[0] * q[1]); }, 0)) / 2;
    const tagged = new Set();
    const end = TO ?? window.DUR;
    for (let t = FROM; t <= end + 1e-6; t += STEP) {
      const r = window.QC(+t.toFixed(3)), f = (k, id, msg) => out.push({ t: +t.toFixed(2), scene: r.scene, k, id, msg });
      for (const im of r.images) {
        const vis = area([Math.max(0, im.box[0]), Math.max(0, im.box[1]), Math.min(W, im.box[2]), Math.min(H, im.box[3])]);
        if (vis < 900) continue;
        if (im.upscale > im.max * 1.001) f('upscale', im.id, `x${im.upscale.toFixed(2)} > cap ${im.max.toFixed(2)}`);
        if (im.aspectErr > Q.aspect_tol) f('aspect', im.id, `stretch ${(im.aspectErr * 100).toFixed(1)} %`);
        if (im.tagged) tagged.add(im.id);
        if (!r.transition && im.recap && !im.tagged) { if (!tagged.has(im.id)) f('recap', im.id, 'recap of evidence never shown with its source tag earlier'); continue; }
        if (!r.transition && !im.decor && !im.tagged) f('untagged', im.id, 'image on screen without a source tag');
        if (!r.transition && im.status && im.status !== 'authentic' && !im.tagged) f('untagged', im.id, `status ${im.status} shown without its label`);
      }
      if (r.transition) continue;
      const tx = r.texts.filter(x => !x.pass);
      for (const x of tx) {
        const b = [x.x0, x.y0, x.x1, x.y1];
        if (x.x1 < 0 || x.y1 < 0 || x.x0 > W || x.y0 > H) continue;
        if (x.x0 < safe || x.y0 < safe || x.x1 > W - safe || x.y1 > H - safe) f('safe', x.id, `[${b.map(Math.round)}] outside title-safe ${safe}px`);
        if (x.px < Q.min_text_px - .01) f('small', x.id, `${x.px.toFixed(1)} px < ${Q.min_text_px}`);
        if (x.maxW && x.w > x.maxW + 1) f('overflow', x.id, `${Math.round(x.w)} > maxW ${Math.round(x.maxW)}`);
        if (hex(x.c) && hex(x.bg)) { const c = ratio(x.c, x.bg), need = x.px >= Q.large_px ? Q.min_contrast_large : Q.min_contrast; if (c < need) f('contrast', x.id, `${c.toFixed(2)} < ${need} (${x.c} on ${x.bg})`); }
      }
      for (let i = 0; i < tx.length; i++) for (let j = i + 1; j < tx.length; j++) {
        const a = tx[i], b = tx[j]; if (a.id === b.id) continue;
        const A = [a.x0, a.y0, a.x1, a.y1], B = [b.x0, b.y0, b.x1, b.y1]; if (inter(A, B) <= 0) continue;
        const qa = a.q || [[a.x0, a.y0], [a.x1, a.y0], [a.x1, a.y1], [a.x0, a.y1]], qb = b.q || [[b.x0, b.y0], [b.x1, b.y0], [b.x1, b.y1], [b.x0, b.y1]];
        const ov = clip(qa, qb), k = (ov.length > 2 ? parea(ov) : 0) / Math.max(1, Math.min(parea(qa), parea(qb)));
        if (k > .12) f('collide', a.id + ' × ' + b.id, `${Math.round(k * 100)} % overlap`);
      }
    }
    return { dur: window.DUR, out };
  }, { STEP, FROM, TO: args.includes('--to') ? +opt('--to') : null, T });
} finally { await browser.close(); closeServer(); }

if (res.err) { console.error(res.err); process.exit(2); }
// collapse runs: one line per (kind, id, scene) with first/last time and count
const g = new Map();
for (const f of res.out) { const k = f.k + '|' + f.id + '|' + f.scene; const e = g.get(k); if (e) { e.t1 = f.t; e.n++; } else g.set(k, { ...f, t0: f.t, t1: f.t, n: 1 }); }
const rows = [...g.values()].sort((a, b) => a.t0 - b.t0);
fs.mkdirSync(path.dirname(OUT), { recursive: true }); fs.writeFileSync(OUT, JSON.stringify({ step: STEP, dur: res.dur, findings: rows }, null, 1));
const byK = rows.reduce((m, r) => (m[r.k] = (m[r.k] || 0) + 1, m), {});
for (const r of rows) console.log(`${r.t0.toFixed(2).padStart(6)}–${r.t1.toFixed(2).padEnd(6)} ${r.k.padEnd(9)} ${r.scene.padEnd(10)} ${r.id}  ${r.msg}${r.n > 1 ? `  (${r.n} frames)` : ''}`);
console.log(`qc: ${rows.length ? Object.entries(byK).map(([k, n]) => `${n} ${k}`).join(', ') : 'clean'} · step ${STEP}s · ${OUT}`);
process.exit(rows.length ? 1 : 0);
