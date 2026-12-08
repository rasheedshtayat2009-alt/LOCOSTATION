// LOCOSTATION · shared scene parts (story-agnostic). Adapted from the Rasheed History engine's common.js: kept the
// general-purpose pattern (typed captions with QC registration, a name/spec plate, a statement caption, raw-coordinate
// helpers for annotating a source scan); dropped what was specific to the evidence-desk aesthetic (index cards,
// halftone backdrops, provenance "authenticity" tag chips) in favour of a plain newsreel-style place/date card
// (core.placeCard) and a technical spec plate fit for a locomotive or a drawing.
import { OPTS, X, W, H, T, IMG, META, clamp, seg, lerp, eo, eio, ess, eoq, hash, rgba, fill, rect, line, txt, tw, liftShadow, grain, qcPanel, leader } from '../core.js';
import { apply, reset } from '../camera.js';

export const S = () => T.type.sizes;
export const M = () => T.layout.margin;

export const typed = (s, u, a, cps = T.motion.type_cps) => s.slice(0, Math.max(0, Math.floor((u - a) * cps)));
export const typedDone = (s, a, cps = T.motion.type_cps) => a + s.length / cps;

// name/role plate (lower third by default): a name in the display face, a role line in tracked label caps, a copper
// hairline drawn first. Used to introduce a locomotive, a person, a place — never drawn over a picture without its
// own dark gradient floor so it stays legible.
export function namePlate(name, role, u, o = {}) {
  const at = o.at ?? 0, x = o.x ?? M(), y = o.y ?? (H - M() - 40), al = o.al || 'left', k = seg(u, at, at + .5), k2 = seg(u, at + .2, at + .7);
  if (k <= 0) return; const sz = o.s || S().name, dir = al === 'right' ? -1 : 1;
  const nw = tw(name, { f: 'display', s: sz, w: 700 });
  line(x, y - sz - 20, x + dir * Math.max(nw, 240) * eo(k), y - sz - 20, rgba(T.color.copper, .7), 2);
  X.save(); X.beginPath(); X.rect(al === 'right' ? x - nw - 20 : x - 4, y - sz * 1.05, nw + 24, sz * 1.35); X.clip();
  txt(name, x, y + (1 - eo(k)) * sz * .9, { f: 'display', s: sz, w: 700, al, c: T.color.text, id: o.id && o.id + '.n', shadow: o.shadow ?? 14 }); X.restore();
  if (role) txt(role.toUpperCase(), x, y + 42, { f: 'mono', s: S().label - 3, w: 500, ls: 2.5, al, c: T.color.copper_text, a: eo(k2), id: o.id && o.id + '.r', shadow: o.shadow ?? 10 });
}

// a technical readout row: LABEL value, mono, for spec cards and engineering explanations
export function specRow(label, value, x, y, u, o = {}) {
  const at = o.at ?? 0, k = eo(seg(u, at, at + .4)); if (k <= 0) return;
  X.save(); X.globalAlpha *= k;
  txt(label.toUpperCase(), x, y, { f: 'mono', s: 15, w: 500, ls: 1.6, c: T.color.text2, id: o.id && o.id + '.l', shadow: o.shadow });
  txt(value, x, y + 34, { f: 'mono', s: o.vs || 30, w: 500, c: o.c || T.color.ivory, id: o.id && o.id + '.v', shadow: o.shadow });
  X.restore();
}

// big caption plate for a key statement over a picture (never a full-screen slide)
export function statement(lines, x, y, u, o = {}) {
  const at = o.at ?? 0, sz = o.s || S().quote, lh = sz * 1.3;
  lines.forEach((L, i) => { const k = seg(u, at + i * .32, at + i * .32 + .55); if (k <= 0) return;
    X.save(); X.beginPath(); X.rect(x - 10, y + i * lh - sz, W, sz * 1.4); X.clip();
    txt(L, x, y + i * lh + (1 - eoq(k)) * sz, { f: o.f || 'display', s: sz, w: o.w || 600, c: o.c || T.color.text, al: o.al, id: o.id && o.id + '.' + i, shadow: o.shadow ?? 10 }); X.restore(); });
}

// chapter/title lettering: the display face, condensed and confident, optionally with a copper rule beneath
export function titleBlock(title, x, y, u, o = {}) {
  const at = o.at ?? 0, k = eo(seg(u, at, at + .6)); if (k <= 0) return;
  X.save(); X.globalAlpha *= k; X.translate(0, (1 - k) * 18);
  if (o.kicker) txt(o.kicker.toUpperCase(), x, y - (o.s || S().title) * .82, { f: 'mono', s: 20, w: 500, ls: 3, c: T.color.copper_text, al: o.al, id: o.id && o.id + '.k' });
  txt(title, x, y, { f: 'display', s: o.s || S().title, w: 700, c: T.color.text, al: o.al, id: o.id && o.id + '.t' });
  if (o.rule !== false) { const w0 = o.ruleW || 120, rx = (o.al === 'center') ? x - w0 / 2 : x; line(rx, y + 26, rx + w0 * eo(seg(u, at + .2, at + .7)), y + 26, T.color.rust, 3); }
  if (o.sub) txt(o.sub, x, y + 56, { f: 'label', s: S().body - 4, w: 400, c: T.color.text2, al: o.al, maxW: o.subW, id: o.id && o.id + '.s' });
  X.restore();
}

export { apply, reset };

// boxes in scene data are written in the coordinates of the raw scan (after any crop); rawBox turns one into the
// prepared asset's own pixels using the crop/scale recorded in the manifest.
export function rawBox(id, b) {
  if (!b) return null; const m = META[id] || {}, c = m.crop || [0, 0], k = 1 / (m.src_per_px || 1);
  return [(b[0] - c[0]) * k, (b[1] - c[1]) * k, (b[2] - b[0]) * k, (b[3] - b[1]) * k];
}
export function rawCrop(id, b) { const im = IMG[id]; if (!b) return { sx: 0, sy: 0, sw: im ? im.width : 1, sh: im ? im.height : 1 }; const r = rawBox(id, b); return { sx: r[0], sy: r[1], sw: r[2], sh: r[3] }; }
