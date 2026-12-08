// Rasheed History · shared scene parts (story-agnostic): prints, index cards, name plates, provenance tags, halftone screens, typing.
import { OPTS, X, W, H, T, IMG, META, clamp, seg, lerp, eo, eio, ess, eoq, hash, rgba, fill, rect, line, txt, tw, font, wrap, tag, img, cover, liftShadow, paperTex, grain, qcPanel } from '../core.js';
import { apply, reset } from '../camera.js';

export const S = () => T.type.sizes;
export const M = () => T.layout.margin;

// visible part of a string being typed at `cps` characters/second from time a (QC still gets the full text through `full`)
export const typed = (s, u, a, cps = T.motion.type_cps) => s.slice(0, Math.max(0, Math.floor((u - a) * cps)));
export const typedDone = (s, a, cps = T.motion.type_cps) => a + s.length / cps;

// a photographic print lying on the desk: paper border, lift shadow, slight rotation. Returns the source → local mapping.
export function print(id, cx, cy, w, o = {}) {
  const im = IMG[id]; if (!im) return null;
  const sx = o.sx ?? 0, sy = o.sy ?? 0, sw = o.sw ?? im.width, sh = o.sh ?? im.height; const h = w * sh / sw, b = o.border ?? Math.round(w * .035);
  X.save(); X.globalAlpha *= o.a ?? 1; X.translate(cx, cy); X.rotate(o.rot || 0); X.translate(-w / 2 - b, -h / 2 - b);
  liftShadow(0, 0, w + b * 2, h + b * (o.caption ? 3.2 : 2), o.elev ?? .1, 1);
  fill(0, 0, w + b * 2, h + b * (o.caption ? 3.2 : 2), o.paper || '#DCD3BE'); paperTex(0, 0, w + b * 2, h + b * 2, .6);
  img(id, sx, sy, sw, sh, b, b, w, h, { tagged: !o.recap, recap: !!o.recap });
  grain(b, b, w, h, o.grain ?? T.grain.photo);
  if (o.caption) txt(o.caption, b, h + b * 2.45, { f: 'type', s: Math.max(15, Math.round(b * .9)), c: T.color.ink, w: 400, id: o.capId, bg: '#DCD3BE' });
  X.restore(); qcPanel(o.qid || id, cx - w / 2 - b, cy - h / 2 - b, w + b * 2, h + b * 2, { layer: 'print' });
  const k = w / sw, r = o.rot || 0, c = Math.cos(r), s = Math.sin(r);
  return { w, h, b, map: (px, py) => { const lx = (px - sx) * k - w / 2, ly = (py - sy) * k - h / 2; return [cx + lx * c - ly * s, cy + lx * s + ly * c]; } };
}

// typed index card (dossier borrow): paper card, ruled, a tab, typewriter lines appearing at `at`
export function indexCard(cx, cy, w, h, lines, u, o = {}) {
  const k = eo(seg(u, o.at ?? 0, (o.at ?? 0) + .5)); if (k <= 0) return;
  X.save(); X.translate(cx + (1 - k) * 60, cy + (1 - k) * 20); X.rotate(o.rot ?? .015); X.globalAlpha *= k;
  liftShadow(-w / 2, -h / 2, w, h, .16, 1);
  fill(-w / 2, -h / 2, w, h, T.color.paper); paperTex(-w / 2, -h / 2, w, h, .9);
  if (o.tab) { fill(-w / 2 + 24, -h / 2 - 34, tw(o.tab, { f: 'mono', s: 15, ls: 2 }) + 34, 36, T.color.paper); paperTex(-w / 2 + 24, -h / 2 - 34, 300, 36, .9); txt(o.tab, -w / 2 + 41, -h / 2 - 10, { f: 'mono', s: 15, ls: 2, c: T.color.ink2, w: 500 }); }
  const top = -h / 2 + 66; line(-w / 2, top, w / 2, top, rgba(T.color.ink2, .55), 1.4);
  for (let y = top + 44; y < h / 2 - 10; y += 44) line(-w / 2 + 2, y, w / 2 - 2, y, rgba(T.color.ink2, .16), 1);
  if (o.head) txt(o.head, -w / 2 + 30, top - 20, { f: 'type', s: 24, w: 700, c: T.color.ink, id: o.id && o.id + '.h', bg: T.color.paper });
  let t = (o.at ?? 0) + .45; const cps = o.cps ?? T.motion.type_cps;
  lines.forEach((L, i) => { const vis = typed(L, u, t, cps); txt(vis, -w / 2 + 30, top + 36 + i * 44, { f: 'type', s: 25, w: 400, c: T.color.ink, bg: T.color.paper });
    // QC sees the whole line once it has started typing (the reader reads as it types)
    if (u >= t) X.save(), X.globalAlpha = 0, txt(L, -w / 2 + 30, top + 36 + i * 44, { f: 'type', s: 25, id: o.id && o.id + '.' + i, bg: T.color.paper, a: 1 }), X.restore();
    t = typedDone(L, t, cps) + .15; });
  grain(-w / 2, -h / 2, w, h, T.grain.paper);
  X.restore();
}
export const cardDone = (lines, at = 0, cps) => lines.reduce((t, L) => typedDone(L, t, cps) + .15, at + .45);
// when and how fast a card types so that it is complete with time left to read it before the scene ends: brisk by default
// (1.6× the typewriter rate), started earlier and typed faster still if the shot is short; never left unfinished on a cut
export function cardPlan(lines, at, dur, hold = 1.6) {
  let cps = T.motion.type_cps * 1.6, a = at ?? .8; const last = dur - hold;
  if (cardDone(lines, a, cps) > last) a = Math.max(.3, last - (cardDone(lines, 0, cps)));
  if (cardDone(lines, a, cps) > last) { const n = lines.reduce((s, L) => s + L.length, 0); cps = Math.min(120, n / Math.max(.3, last - a - .45 - .15 * lines.length)); }
  return { at: a, cps };
}

// name plate (lower left by default): name in the display serif, role in spaced condensed caps, a paper hairline drawn first
export function namePlate(name, role, u, o = {}) {
  const at = o.at ?? 0, x = o.x ?? M(), y = o.y ?? (H - M() - 40), al = o.al || 'left', k = seg(u, at, at + .5), k2 = seg(u, at + .25, at + .8);
  if (k <= 0) return; const sz = o.s || S().name, dir = al === 'right' ? -1 : 1;
  const nw = tw(name, { f: 'display', s: sz, w: 500 });
  line(x, y - sz - 22, x + dir * Math.max(nw, 260) * eo(k), y - sz - 22, rgba(T.color.paper, .55), 1.5);
  X.save(); X.beginPath(); X.rect(al === 'right' ? x - nw - 20 : x - 4, y - sz * 1.05, nw + 24, sz * 1.35); X.clip();
  txt(name, x, y + (1 - eo(k)) * sz * .9, { f: 'display', s: sz, w: 500, al, c: T.color.text, id: o.id && o.id + '.n', shadow: o.shadow }); X.restore();
  if (role) txt(role.toUpperCase(), x, y + 46, { f: 'label', s: S().label, w: 500, ls: 3, al, c: T.color.text2, a: eo(k2), id: o.id && o.id + '.r', shadow: o.shadow });
}

// provenance tag under an asset: uses the asset's manifest tag + status unless overridden
export function srcTag(id, x, y, u, o = {}) {
  if (!OPTS.tags) return;   // the producer credits pictures in the video description, not on screen (film.json tags:true brings them back)
  const m = META[id] || {}; const a = (o.at == null ? 1 : seg(u, o.at, o.at + .4)) * (o.a ?? 1); if (a <= 0) return;
  return tag(o.text || m.tag || '', x, y, { status: o.status || m.status, a, id: o.id, al: o.al, bg: o.bg, pass: o.pass ?? true });
}

// halftone screen of an asset (dossier borrow): light dots on dark, 45° screen, cached per (id, cell)
const HT = {};
export function halftone(id, cell = 9) {
  const key = id + ':' + cell; if (HT[key]) return HT[key]; const im = IMG[id]; if (!im) return null;
  const s = Math.min(1, 1400 / im.width), w = Math.round(im.width * s), h = Math.round(im.height * s);
  const tmp = document.createElement('canvas'); tmp.width = w; tmp.height = h; const tx = tmp.getContext('2d'); tx.drawImage(im, 0, 0, w, h); const d = tx.getImageData(0, 0, w, h).data;
  const out = document.createElement('canvas'); out.width = w; out.height = h; const o = out.getContext('2d'); o.fillStyle = T.color.paper;
  const ang = Math.PI / 4, c = Math.cos(ang), sn = Math.sin(ang), R = Math.hypot(w, h);
  for (let i = -R; i < R; i += cell) for (let j = -R; j < R; j += cell) {
    const x = w / 2 + i * c - j * sn, y = h / 2 + i * sn + j * c; if (x < 0 || y < 0 || x >= w || y >= h) continue;
    const p = ((y | 0) * w + (x | 0)) * 4, L = (d[p] + d[p + 1] + d[p + 2]) / 765; const f = Math.min(1, Math.min(x, w - x, y, h - y) / (Math.min(w, h) * .22)), r = cell * .56 * Math.sqrt(L) * f * f * (3 - 2 * f); if (r < .35) continue;
    o.beginPath(); o.arc(x, y, r, 0, Math.PI * 2); o.fill();
  }
  return HT[key] = out;
}

// a typed date/label slug in the corner of a scene ("31 JULY 1910 · FATHER POINT")
export function slug(s, u, o = {}) {
  const at = o.at ?? .3, x = o.x ?? M(), y = o.y ?? M() + 10, F = { f: 'mono', s: o.s || 20, w: 500, ls: 2.5 }; const vis = typed(s, u, at, o.cps || 30); if (!vis) return;
  // backing slip (as on source tags), so a slug stays legible over paper; grows with the typed text
  if (o.plate !== false && (o.al || 'left') === 'left') { const w = tw(vis, F); X.save(); X.globalAlpha *= .78 * ess(seg(u, at, at + .25)); X.beginPath(); X.roundRect(x - 12, y - 24, w + 24, 34, 3); X.fillStyle = T.color.black; X.fill(); X.restore(); }
  txt(vis, x, y, { ...F, c: o.c || T.color.text, al: o.al, shadow: 10 });
  // register the full slug for readcheck/QC (drawn fully transparent: the typed text above is what shows)
  if (u >= at) txt(s, x, y, { ...F, al: o.al, id: o.id, c: 'rgba(0,0,0,0)', a: 1 });
}

// big caption plate for a key statement over a picture (never a full-screen slide)
export function statement(lines, x, y, u, o = {}) {
  const at = o.at ?? 0, sz = o.s || S().quote, lh = sz * 1.32;
  lines.forEach((L, i) => { const k = seg(u, at + i * .35, at + i * .35 + .6); if (k <= 0) return;
    X.save(); X.beginPath(); X.rect(x - 10, y + i * lh - sz, W, sz * 1.4); X.clip();
    txt(L, x, y + i * lh + (1 - eoq(k)) * sz, { f: o.f || 'display', s: sz, w: o.w || 500, it: o.it, c: o.c || T.color.text, al: o.al, id: o.id && o.id + '.' + i, shadow: o.shadow }); X.restore(); });
}

export { apply, reset };

// boxes in scene data are written in the coordinates of the raw scan (after rotation, before crop): [x0, y0, x1, y1].
// rawBox() turns one into the prepared asset's pixels [x, y, w, h] using the crop and scale recorded in the manifest.
export function rawBox(id, b) {
  if (!b) return null; const m = META[id] || {}, c = m.crop || [0, 0], k = 1 / (m.src_per_px || 1);
  return [(b[0] - c[0]) * k, (b[1] - c[1]) * k, (b[2] - b[0]) * k, (b[3] - b[1]) * k];
}
export const rawPt = (id, p) => { const b = rawBox(id, [p[0], p[1], p[0], p[1]]); return [b[0], b[1]]; };
// a source crop given in raw coordinates → {sx, sy, sw, sh} in asset pixels (whole asset when absent)
export function rawCrop(id, b) { const im = IMG[id]; if (!b) return { sx: 0, sy: 0, sw: im ? im.width : 1, sh: im ? im.height : 1 }; const r = rawBox(id, b); return { sx: r[0], sy: r[1], sw: r[2], sh: r[3] }; }
