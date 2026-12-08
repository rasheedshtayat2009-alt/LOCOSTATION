// Archival motion picture: real film shot by the newsreel cameramen, played at its own frame rate (a 24 fps film transfer is
// inverse-telecined by tools/clipprep.py; nothing is interpolated, colourised, upscaled by AI or "restored"). Shots play back to back
// with the editor's hard cuts; the camera adds only a slow push. A freeze can hold one real frame as a print on the desk and set the
// person's name beside it. Never a red ring on a person (channel rule, 7 Dec 2026): red rings are for places, words and objects.
// No on-screen source tags: credits go in the description.
//
// p (clip mode):  {clip: 'eichmann', shots: [{shot: 'court', a?: s, b?: s, z?: [1, 1.04], fx?: .5, fy?: .45}, ...],
//                  mode: 'full' | 'gate' | 'print', caption?, slug?, slugAt?,
//                  sound: 'bed' (default: the film's own soundtrack, low, under the narration) | 'full' (heard as the film, e.g. a speech
//                         in a pause of the narration) | 'off',
//                  freeze?: {frame?: n (1-based, in the last shot; default its last frame), hold: s, name, role?, side?: 'left' | 'right'}}
// p (legacy still-frames mode, as in earlier films): {frames: [asset ids] | {prefix, n}, fps, aspect, w, weave, flicker, start, loop, slug}
import { X, W, H, T, IMG, clamp, seg, ess, eo, hash, fill, img, grain, rgba, lerp, txt, tw, liftShadow, paperTex, desk, ringBox, flash, qcPanel } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, srcTag, slug, M, namePlate, typed } from './common.js';

// ── frames: loaded on demand (a long film has tens of thousands), kept in a small cache ──
const CACHE = new Map(), MAX = 360;
function frame(url) {
  let e = CACHE.get(url);
  if (!e) { const im = new Image(); e = { im, ok: false, p: null }; im.src = url; e.p = im.decode().then(() => { e.ok = true; }, () => { console.warn('missing frame', url); });
    CACHE.set(url, e); if (CACHE.size > MAX) { for (const k of CACHE.keys()) { if (CACHE.size <= MAX) break; if (k !== url) CACHE.delete(k); } } }
  else { CACHE.delete(url); CACHE.set(url, e); }             // most recently used last
  return e;
}
const url = (sc, shot, n) => `assets/clips/${sc.p.clip}/${shot}/f${String(n).padStart(4, '0')}.jpg`;

// the playlist: shot → frame range → start time on the scene clock
function plan(sc) {
  const C = sc._clip, fps = C.fps, L = []; let t = 0;
  sc.p.shots.forEach((s, i) => {
    const m = C.shots[s.shot]; if (!m) throw new Error(`${sc.id}: clip ${sc.p.clip} has no shot "${s.shot}"`);
    let n0 = Math.max(1, Math.round((s.a ?? 0) * fps) + 1), n1 = Math.min(m.n, s.b != null ? Math.round(s.b * fps) : m.n);
    const last = i === sc.p.shots.length - 1; if (last && sc.p.freeze?.frame) n1 = Math.min(n1, sc.p.freeze.frame);
    const d = (n1 - n0 + 1) / fps; L.push({ ...s, n0, n1, t0: t, t1: t + d }); t += d;
  });
  sc._play = L; sc._end = t;
}
// which real frame is on screen at u (held on the last one after the playlist ends)
function at(sc, u) {
  const L = sc._play; let s = L[L.length - 1];
  for (const q of L) if (u < q.t1) { s = q; break; }
  const n = Math.min(s.n1, s.n0 + Math.floor(Math.max(0, u - s.t0) * sc._clip.fps + 1e-6));
  return { s, n, k: clamp((u - s.t0) / (s.t1 - s.t0)) };
}

// where the picture sits for each mode (centre, width, height, rotation) and how the surround looks
function box(mode, ar) {
  if (mode === 'gate') { const w = Math.min(1500, (H - 150) * ar); return { cx: W / 2, cy: H / 2 - 8, w, h: w / ar, rot: 0 }; }
  if (mode === 'print') { const h = H * .7; return { cx: W / 2 + 20, cy: H * .47, w: h * ar, h, rot: -.012 }; }
  return { cx: W / 2, cy: H / 2, w: H * ar, h: H, rot: 0 };   // full: the whole frame height, the film's own 4:3 shape
}
const PAPER = '#DCD3BE';

function picture(e, sc, q, B, o = {}) {
  const p = sc.p, im = e && e.ok ? e.im : null; if (!im) return;
  const z = q.s.z ? lerp(q.s.z[0], q.s.z[1], ess(q.k)) : 1, sw = im.width / z, sh = im.height / z;
  const sx = (im.width - sw) * (q.s.fx ?? .5), sy = (im.height - sh) * (q.s.fy ?? .5);
  X.save(); X.translate(B.cx, B.cy); X.rotate(B.rot);
  const x = -B.w / 2, y = -B.h / 2;
  if (o.border > 0) { const b = o.border, ph = B.h + b * 2 + (o.cap ? b * 2.2 : 0);
    X.save(); X.globalAlpha *= o.pa ?? 1; liftShadow(x - b, y - b, B.w + b * 2, ph, .1, 1); fill(x - b, y - b, B.w + b * 2, ph, PAPER); paperTex(x - b, y - b, B.w + b * 2, ph, .6); X.restore(); }
  X.save(); X.beginPath(); if (o.round) X.roundRect(x, y, B.w, B.h, o.round); else X.rect(x, y, B.w, B.h); X.clip();
  const wv = o.weave || 0, wx = (hash(q.n * 7 + 1) - .5) * 2 * wv, wy = (hash(q.n * 13 + 5) - .5) * 2 * wv;
  X.drawImage(im, sx, sy, sw, sh, x + wx, y + wy, B.w, B.h);
  if (o.flicker) { const f = (hash(q.n * 31 + 3) - .5) * 2 * o.flicker; X.globalAlpha = Math.abs(f); fill(x, y, B.w, B.h, f > 0 ? '#fff' : '#000'); }
  X.restore(); grain(x, y, B.w, B.h, o.grain ?? .06);
  X.restore();
  // the frame→screen map for marks (ring boxes are given in 0..1 of the frame)
  const c = Math.cos(B.rot), s = Math.sin(B.rot);
  return (fx, fy) => { const lx = ((fx * im.width - sx) / sw - .5) * B.w, ly = ((fy * im.height - sy) / sh - .5) * B.h; return [B.cx + lx * c - ly * s, B.cy + lx * s + ly * c]; };
}

const legacy = p => Array.isArray(p.frames) ? p.frames : Array.from({ length: p.frames.n }, (_, i) => `${p.frames.prefix}${String(i + 1).padStart(3, '0')}`);
function drawLegacy(u, sc, cam) {   // the still-frame sequence footage of earlier films, unchanged
  const p = sc.p, F = legacy(p), fps = p.fps ?? 16; let i = Math.floor((u + (p.start ?? 0)) * fps); i = p.loop ? i % F.length : Math.min(i, F.length - 1);
  const id = F[Math.max(0, i)], im = IMG[id]; fill(0, 0, W, H, '#050506');
  apply(cam, 1);
  const ar = p.aspect ?? (im ? im.width / im.height : 4 / 3), w = Math.min(p.w ?? 1500, (H - 140) * ar), h = w / ar, x = (W - w) / 2, y = (H - h) / 2 - 10;
  const wx = (hash(i * 7 + 1) - .5) * 2 * (p.weave ?? 1.2), wy = (hash(i * 13 + 5) - .5) * 2 * (p.weave ?? 1.2);
  if (im) { X.save(); X.beginPath(); X.roundRect(x, y, w, h, 10); X.clip(); img(id, 0, 0, im.width, im.height, x + wx, y + wy, w, h, { tagged: true });
    const f = (hash(i * 31 + 3) - .5) * 2 * (p.flicker ?? .035); X.globalAlpha = Math.abs(f); fill(x, y, w, h, f > 0 ? '#fff' : '#000'); X.restore(); grain(x, y, w, h, T.grain.photo * 1.2); }
  reset();
  if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .3, id: sc.id + '.slug' });
  srcTag(id, M(), H - M() + 30, u, { at: p.tagAt ?? .5, id: sc.id + '.tag', text: p.tag });
}

export default {
  async load(sc) {
    if (!sc.p.clip) return;
    sc._clip = await (await fetch(`assets/clips/${sc.p.clip}/clip.json`)).json(); plan(sc);
    const need = sc._end + (sc.p.freeze ? sc.p.freeze.hold : 0);
    if (need > sc.dur + .05) console.warn(`${sc.id}: footage runs ${need.toFixed(2)} s, scene is ${sc.dur.toFixed(2)} s (the end is held, not cut)`);
  },
  // called (and awaited) by the film before each render: the frame on screen must be decoded; the next second is fetched ahead
  async prepare(sc, u) {
    if (!sc.p.clip) return;
    const q = at(sc, u), e = frame(url(sc, q.s.shot, q.n));
    let s = q.s, n = q.n; for (let i = 0; i < 24; i++) { n++; if (n > s.n1) { const j = sc._play.indexOf(s) + 1; if (j >= sc._play.length) break; s = sc._play[j]; n = s.n0; } frame(url(sc, s.shot, n)); }
    await e.p;
  },
  camera(sc) { const m = sc.p.mode; return preset(sc.cam || (m === 'print' ? { move: 'push', z0: 1.0, z1: 1.035 } : { move: 'hold' }), sc.dur); },
  events(sc) {
    if (!sc.p.clip) return [{ t: 0, k: 'projector', dur: sc.dur }];
    const ev = sc.p.mode === 'gate' ? [{ t: 0, k: 'projector', dur: sc.dur }] : [];
    sc._play.forEach((s, i) => { if (i) ev.push({ t: +s.t0.toFixed(3), k: 'filmcut' }); });   // the editor's cuts inside the film: silent (the film's own sound carries them)
    if (sc.p.freeze) ev.push({ t: +sc._end.toFixed(3), k: 'freeze' });
    return ev;
  },
  draw(u, sc, cam) {
    const p = sc.p; if (!p.clip) return drawLegacy(u, sc, cam);
    const mode = p.mode || 'full', q = at(sc, u), e = frame(url(sc, q.s.shot, q.n)), ar = sc._clip.w / sc._clip.h;
    const F = p.freeze, fu = F ? u - sc._end : -1, fk = F ? ess(seg(fu, .15, 1.0)) : 0;     // freeze: the held frame becomes a print on the desk
    const B0 = box(mode, ar), B1 = F ? { ...box('print', ar), ...(F.side === 'right' ? { cx: W * .38 } : { cx: W * .62 }), rot: F.side === 'right' ? .014 : -.014 } : B0;
    if (F) B1.h = H * .72, B1.w = B1.h * ar;
    const B = fk > 0 ? { cx: lerp(B0.cx, B1.cx, fk), cy: lerp(B0.cy, B1.cy, fk), w: lerp(B0.w, B1.w, fk), h: lerp(B0.h, B1.h, fk), rot: lerp(B0.rot, B1.rot, fk) } : B0;
    // surround
    if (mode === 'print' || fk > 0) { if (mode !== 'print') fill(0, 0, W, H, '#060607'); X.save(); X.globalAlpha = mode === 'print' ? 1 : fk; desk(W * .5, H * .4, 1300); X.restore(); }
    else fill(0, 0, W, H, mode === 'gate' ? '#050506' : '#0A0B0D');
    apply(cam, 1);
    const isPrint = mode === 'print', border = isPrint ? Math.round(B.w * .03) : (fk > 0 ? Math.round(B.w * .03) : 0);
    const map = picture(e, sc, q, B, { border, pa: isPrint ? 1 : fk, cap: isPrint && !!p.caption, round: mode === 'gate' && fk === 0 ? 10 : 0,
      weave: mode === 'gate' && fk === 0 ? .8 : 0, flicker: mode === 'gate' && fk === 0 ? .025 : 0 });
    // full mode: the black edges of the transfer melt into the surround instead of a hard line
    if (mode === 'full' && fk < 1) { X.save(); X.globalAlpha = 1 - fk; for (const sgn of [-1, 1]) { const ex = B.cx + sgn * B.w / 2, g = X.createLinearGradient(ex - sgn * 26, 0, ex, 0);
      g.addColorStop(0, 'rgba(10,11,13,0)'); g.addColorStop(1, 'rgba(10,11,13,1)'); X.fillStyle = g; X.fillRect(Math.min(ex, ex - sgn * 26), 0, 26, H); } X.restore(); }
    if (isPrint && p.caption) { const b = border, cx = B.cx, cy = B.cy; X.save(); X.translate(cx, cy); X.rotate(B.rot);
      txt(typed(p.caption, u, .8, 26), -B.w / 2, B.h / 2 + b * 2.15, { f: 'type', s: Math.max(20, Math.round(b * .82)), c: T.color.ink, w: 400, bg: PAPER }); X.restore(); }
    if (map) qcPanel(sc.id + '.film', B.cx - B.w / 2, B.cy - B.h / 2, B.w, B.h, { layer: fk > 0 || isPrint ? 'print' : 'image' });
    // freeze: a brief shutter pop, then the name set beside the print (never on the picture, never a ring on the person)
    if (F && fu >= 0) {
      flash(.22 * (1 - seg(fu, 0, .22)));
      if (F.box) console.warn(`${sc.id}: freeze.box ignored — no red rings on people`);
      if (F.name) { const right = F.side === 'right'; namePlate(F.name, F.role, fu, { at: 1.1, al: right ? 'right' : 'left', x: right ? W - M() : M(), y: H - M() - 70, id: sc.id + '.name', shadow: 10 }); }
    }
    reset();
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .4, id: sc.id + '.slug' });
  },
};
