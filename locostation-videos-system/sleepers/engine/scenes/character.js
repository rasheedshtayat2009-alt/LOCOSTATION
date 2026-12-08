// Character introduction: a print of the person (or a locomotive) on the desk under the key light, an enlarged halftone of
// the same picture far behind (dossier borrow, parallax depth .35), a typed index card, and a name plate.
// p: {photo, crop:[x0,y0,x1,y1], side:'left'|'right' (where the words go), print:{w, rot, x, y, enter},
//     name, role, nameAt, card:{tab, head, lines[], at}, halftone:{cell, a} | false, extra:[{id, crop, x, y, w, rot, at, caption, tagAt, tagText, tagX, tagY}], tagAt,
//     loco:{model, builder, year, wheels, power, speed, weight, tractive_effort, rows:[[label,value]], tab, at}}
//   loco is the locomotive-card variant: the same typed index card, formatted as a data plate. Give only the fields the
//   narration actually uses — the card shows nothing else. `model` (e.g. "LNER Class A4 4468 Mallard") is its header line.
//   `rows` adds verbatim [label, value] lines after the named fields, for whatever a specific source document verifies
//   (cylinder bore/stroke, boiler pressure, wheelbase…) without forcing it into a field it doesn't fit.
import { X, W, H, T, IMG, clamp, seg, eo, eio, ess, desk, fill, grain, rgba } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, print, indexCard, cardDone, cardPlan, namePlate, srcTag, halftone, rawCrop, M } from './common.js';

const geo = (sc) => {
  const p = sc.p, R = (p.side || 'left') === 'left', pr = p.print || {};
  return { R, px: pr.x ?? (R ? 1290 : 640), py: pr.y ?? 500, pw: pr.w ?? 540, rot: pr.rot ?? (R ? .018 : -.022),
    cx: R ? (pr.x ?? 1290) - (pr.w ?? 540) / 2 - 230 : (pr.x ?? 640) + (pr.w ?? 540) / 2 + 230, cy: (pr.y ?? 500) + 150, nx: R ? M() : W - M() };
};

// loco → {tab, head, lines[], at}: rows in the order a shed foreman's data plate would give them, each only if supplied.
function locoCard(l) {
  const rows = [['BUILDER', l.builder], ['BUILT', l.year], ['WHEELS', l.wheels], ['POWER', l.power],
    ['MAX SPEED', l.speed], ['WEIGHT', l.weight], ['TRACTIVE EFFORT', l.tractive_effort]].filter(([, v]) => v).concat(l.rows || []);
  const w = Math.max(0, ...rows.map(([k]) => k.length));
  return { tab: l.tab || 'DATA PLATE', head: l.model, lines: rows.map(([k, v]) => `${k.padEnd(w + 2)}${v}`), at: l.at };
}
const cardOf = p => p.loco ? locoCard(p.loco) : p.card;

export default {
  camera(sc) { const g = geo(sc); return preset(sc.cam || { move: 'push', focus: [W / 2 + (g.px - W / 2) * .25, H / 2], z0: 1.0, z1: 1.06 }, sc.dur); },
  events(sc) { const p = sc.p, ev = []; if ((p.print || {}).enter !== false) ev.push({ t: .05, k: 'paper' });
    const card = cardOf(p); if (card) { const cp = cardPlan(card.lines, card.at, sc.dur); ev.push({ t: cp.at + .45, k: 'type', dur: cardDone(card.lines, cp.at, cp.cps) - cp.at - .45 }); }
    if (p.name) ev.push({ t: p.nameAt ?? 1.2, k: 'tick' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, g = geo(sc), ht = p.halftone === false ? null : halftone(p.photo, (p.halftone || {}).cell || 8);
    apply(cam, .3); desk(g.px - 160, g.py - 120, 1300);
    // far layer: halftone enlargement on the words' side, very low
    if (ht) { const hh = H * 1.25, hw = hh * ht.width / ht.height, hx = g.R ? -hw * .18 : W - hw * .82;
      X.save(); X.globalAlpha = ((p.halftone || {}).a ?? .11) * ess(seg(u, 0, 1.2)); X.drawImage(ht, hx, -H * .12, hw, hh); X.restore(); }
    // extras (letters, second prints) sit on the desk behind the main print
    for (const e of p.extra || []) { const k = eo(seg(u, e.at ?? 0, (e.at ?? 0) + .7)); if (k <= 0) continue; apply(cam, e.depth ?? .9);
      const c = rawCrop(e.id, e.crop), em = print(e.id, e.x + (1 - k) * 80, e.y, e.w, { ...c, rot: e.rot ?? -.03, a: k, caption: e.caption, elev: .07 });
      // a second print that is a person or evidence in its own right carries its own source tag (opt-in: tagAt; tagText = a shorter on-screen form, tagX/tagY = where it fits)
      if (em && e.tagAt != null) srcTag(e.id, e.tagX ?? e.x - e.w / 2 - em.b, e.tagY ?? e.y + em.h / 2 + em.b * (e.caption ? 2.2 : 1) + 38, u, { at: e.tagAt, id: sc.id + '.' + e.id + '.tag', text: e.tagText }); }
    // the print
    apply(cam, 1); const c = rawCrop(p.photo, p.crop), en = (p.print || {}).enter === false ? 1 : eo(seg(u, 0, .9));
    const pm = print(p.photo, g.px + (1 - en) * (g.R ? 90 : -90), g.py + (1 - en) * 30, g.pw, { ...c, rot: g.rot * (2 - en), a: ess(seg(u, 0, .35)), elev: .1 + (1 - en) * .2 });
    if (pm) srcTag(p.photo, g.px - g.pw / 2 - pm.b, g.py + pm.h / 2 + pm.b + 38, u, { at: p.tagAt ?? 1.0, id: sc.id + '.tag' });
    // index card (depth 1.12: it lies above the print, nearer the lens)
    const card = cardOf(p);
    if (card) { apply(cam, 1.12); const cp = cardPlan(card.lines, card.at, sc.dur); indexCard(g.cx, g.cy, 640, 300, card.lines, u, { at: cp.at, cps: cp.cps, tab: card.tab, head: card.head, id: sc.id + '.card', rot: g.R ? -.012 : .014 }); }
    reset();
    if (p.name) namePlate(p.name, p.role, u, { at: p.nameAt ?? 1.2, x: g.nx, al: g.R ? 'left' : 'right', id: sc.id + '.name' });
  },
};
