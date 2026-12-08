// LOCOSTATION · full-screen authentic footage (scene family 1) and archival film presentation (family 4)
// Real railway film, played back at its own cutting, frame by frame, from a sequence of JPEGs extracted by
// tools/clipprep.py (ffmpeg) from the licensed source — nothing here generates, interpolates or colourises a frame.
// Adapted from the Rasheed History engine's footage.js: the frame-cache/playlist technique (decode real frames on
// demand, scrub to any time deterministically) is reused near verbatim — it is generic video-from-stills playback,
// not an evidence-desk device. Dropped: the desk surround, the freeze-to-print-with-name-plate device (kept simpler
// here: a plain namePlate when a freeze needs one), the "never colourise" grade (irrelevant: colour footage here
// keeps its own colour; black-and-white footage keeps its own silver, neither is tinted).
//
// p: { clip: 'id', shots: [{shot:'a', a?:s, b?:s, z?:[1,1.05], fx?:.5, fy?:.5}], mode: 'full' | 'gate',
//      place?, date?, caption? }
import { X, W, H, clamp, seg, ess, eo, hash, fill, grain, lerp, qcPanel, placeCard } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset } from './common.js';

const CACHE = new Map(), MAX = 300;
function frame(url) {
  let e = CACHE.get(url);
  if (!e) { const im = new Image(); e = { im, ok: false, p: null }; im.src = url; e.p = im.decode().then(() => { e.ok = true; }, () => { console.warn('missing frame', url); });
    CACHE.set(url, e); if (CACHE.size > MAX) { for (const k of CACHE.keys()) { if (CACHE.size <= MAX) break; if (k !== url) CACHE.delete(k); } } }
  else { CACHE.delete(url); CACHE.set(url, e); }
  return e;
}
const url = (sc, shot, n) => `assets/clips/${sc.p.clip}/${shot}/f${String(n).padStart(4, '0')}.jpg`;

function plan(sc) {
  const C = sc._clip, fps = C.fps, L = []; let t = 0;
  sc.p.shots.forEach((s) => {
    const m = C.shots[s.shot]; if (!m) throw new Error(`${sc.id}: clip ${sc.p.clip} has no shot "${s.shot}"`);
    const n0 = Math.max(1, Math.round((s.a ?? 0) * fps) + 1), n1 = Math.min(m.n, s.b != null ? Math.round(s.b * fps) : m.n);
    const d = (n1 - n0 + 1) / fps; L.push({ ...s, n0, n1, t0: t, t1: t + d }); t += d;
  });
  sc._play = L; sc._end = t;
}
function at(sc, u) {
  const L = sc._play; let s = L[L.length - 1];
  for (const q of L) if (u < q.t1) { s = q; break; }
  const n = Math.min(s.n1, s.n0 + Math.floor(Math.max(0, u - s.t0) * sc._clip.fps + 1e-6));
  return { s, n, k: clamp((u - s.t0) / (s.t1 - s.t0)) };
}
function box(mode, ar) {
  if (mode === 'gate') { const w = Math.min(1500, (H - 160) * ar); return { cx: W / 2, cy: H / 2 - 10, w, h: w / ar }; }
  return { cx: W / 2, cy: H / 2, w: H * ar >= W ? W : H * ar, h: H * ar >= W ? W / ar : H };
}

function picture(e, sc, q, B, o = {}) {
  const im = e && e.ok ? e.im : null; if (!im) return;
  const z = q.s.z ? lerp(q.s.z[0], q.s.z[1], ess(q.k)) : 1, sw = im.width / z, sh = im.height / z;
  const sx = (im.width - sw) * (q.s.fx ?? .5), sy = (im.height - sh) * (q.s.fy ?? .5);
  X.save(); X.translate(B.cx, B.cy); const x = -B.w / 2, y = -B.h / 2;
  X.save(); X.beginPath(); if (o.round) X.roundRect(x, y, B.w, B.h, o.round); else X.rect(x, y, B.w, B.h); X.clip();
  X.drawImage(im, sx, sy, sw, sh, x, y, B.w, B.h);
  if (o.flicker) { const f = (hash(q.n * 31 + 3) - .5) * 2 * o.flicker; X.globalAlpha = Math.abs(f); fill(x, y, B.w, B.h, f > 0 ? '#fff' : '#000'); }
  X.restore(); grain(x, y, B.w, B.h, o.grain ?? .05);
  X.restore();
}

export default {
  async load(sc) {
    if (!sc.p.clip) return;
    sc._clip = await (await fetch(`assets/clips/${sc.p.clip}/clip.json`)).json(); plan(sc);
    if (sc._end > sc.dur + .05) console.warn(`${sc.id}: footage runs ${sc._end.toFixed(2)}s, scene is ${sc.dur.toFixed(2)}s (held on the last frame, not cut)`);
  },
  async prepare(sc, u) {
    if (!sc.p.clip) return;
    const q = at(sc, u), e = frame(url(sc, q.s.shot, q.n));
    let s = q.s, n = q.n; for (let i = 0; i < 20; i++) { n++; if (n > s.n1) { const j = sc._play.indexOf(s) + 1; if (j >= sc._play.length) break; s = sc._play[j]; n = s.n0; } frame(url(sc, s.shot, n)); }
    await e.p;
  },
  camera(sc) { return preset(sc.cam || { move: 'hold' }, sc.dur); },
  events(sc) {
    if (!sc.p.clip) return [];
    const ev = sc.p.mode === 'gate' ? [{ t: 0, k: 'projector', dur: sc.dur }] : [{ t: 0, k: 'locomotive', dur: sc.dur }];
    sc._play.forEach((s, i) => { if (i) ev.push({ t: +s.t0.toFixed(3), k: 'cut' }); });
    return ev;
  },
  draw(u, sc, cam) {
    const p = sc.p; if (!p.clip) return;
    const mode = p.mode || 'full', q = at(sc, u), e = frame(url(sc, q.s.shot, q.n)), ar = sc._clip.w / sc._clip.h;
    fill(0, 0, W, H, mode === 'gate' ? '#050607' : '#090B0D');
    apply(cam, 1);
    const B = box(mode, ar);
    picture(e, sc, q, B, { round: mode === 'gate' ? 8 : 0, flicker: mode === 'gate' ? .02 : 0 });
    // the transfer's own edges melt into the surround rather than a hard line, when the frame doesn't fill the screen
    if (B.w < W - 2) { X.save(); for (const sgn of [-1, 1]) { const ex = B.cx + sgn * B.w / 2, g = X.createLinearGradient(ex - sgn * 30, 0, ex, 0);
      g.addColorStop(0, 'rgba(9,11,13,0)'); g.addColorStop(1, 'rgba(9,11,13,1)'); X.fillStyle = g; X.fillRect(Math.min(ex, ex - sgn * 30), 0, 30, H); } X.restore(); }
    reset();
    if (p.place && u > (p.placeAt ?? .3)) placeCard(p.place, p.date, 56, 56, { a: eo(seg(u, p.placeAt ?? .3, (p.placeAt ?? .3) + .3)) });
  },
};
