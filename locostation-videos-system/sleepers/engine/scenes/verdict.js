// Verdict / conclusion: the room (a real photograph) on the left; on the right, strips cut from a printed transcript or report
// lie on the desk. An optional clock readout counts elapsed time between the two times the record gives (a jury's absence, a
// board of trade inquiry's recess, the gap before a signal was cleared); the conclusion arrives in silence, set in the display
// serif with one red hairline; other outcomes follow as quiet rows. Restraint: no stamp, no shake, no flash.
// p: {photo, photoCrop, doc, strips:[{box, at, y, w, rot, marks:[{t:'hl'|'under'|'ring', box, at, c}]}],
//     clock:{from:'2:15', to:'2:42', at, dur, label, result}, verdict:{text, sub, at, date}, others:[{name, result, date, at}], slug, dimAt}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, eio, ess, eoq, rgba, fill, line, txt, tw, desk, paperObj, highlight, ring, ringBox, poly, grain, plate } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, srcTag, rawBox, rawCrop, slug, M, S } from './common.js';


const mins = s => { const [h, m] = s.split(/[:.]/).map(Number); return h * 60 + m; };
const hhmm = v => `${Math.floor(v / 60)}:${String(Math.round(v % 60)).padStart(2, '0')}`;

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', focus: [W / 2 + 60, H / 2], z0: 1.0, z1: 1.05 }, sc.dur); },
  events(sc) { const p = sc.p, ev = []; for (const s of p.strips || []) { ev.push({ t: s.at, k: 'paper' }); for (const m of s.marks || []) ev.push({ t: m.at, k: m.t === 'hl' ? 'marker' : 'pen' }); }
    if (p.clock) ev.push({ t: p.clock.at, k: 'clock', dur: p.clock.dur ?? 3 });
    if (p.verdict) ev.push({ t: p.verdict.at, k: 'verdict' });
    for (const o of p.others || []) ev.push({ t: o.at, k: 'tick' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, dim = p.dimAt != null ? ess(seg(u, p.dimAt, p.dimAt + 1.2)) : 0;
    apply(cam, .4); desk(1300, 380, 1500);
    // the room
    apply(cam, .85); const c = rawCrop(p.photo, p.photoCrop), pw = p.photoW ?? 900, ph = pw * c.sh / c.sw, px = p.photoX ?? M(), py = p.photoY ?? (H - ph) / 2 - 20;
    X.save(); X.globalAlpha = 1 - dim * .55; plate(p.photo, px, py, pw, ph, { fx: .5, fy: .5, z: 1 + u * .004, tagged: true }); X.restore();
    srcTag(p.photo, px, py + ph + 36, u, { at: .6, id: sc.id + '.ptag', a: 1 - dim });
    // transcript strips
    apply(cam, 1); const rx = p.colX ?? 1060, rw = p.colW ?? 770;
    for (const [i, s] of (p.strips || []).entries()) { const k = eoq(seg(u, s.at, s.at + .8)); if (k <= 0) continue; const b = rawBox(p.doc, s.box), w = s.w ?? rw, kk = w / b[2], h = b[3] * kk;
      X.save(); X.translate(rx + (1 - k) * 120, s.y); X.rotate(s.rot ?? (i % 2 ? .012 : -.01)); X.globalAlpha = k;
      paperObj(p.doc, 0, 0, w, { sx: b[0], sy: b[1], sw: b[2], sh: b[3], elev: .06 + (1 - k) * .2, qid: sc.id + '.strip' + i, tagged: true });
      for (const m of s.marks || []) { const mk = seg(u, m.at, m.at + (m.t === 'hl' ? T.motion.highlight : T.motion.draw_ring)); if (mk <= 0) continue; const mb = rawBox(p.doc, m.box); const x = (mb[0] - b[0]) * kk, y = (mb[1] - b[1]) * kk, ww = mb[2] * kk, hh = mb[3] * kk;
        if (m.t === 'hl') highlight(x, y - 2, ww, hh + 4, mk, m.c === 'red' ? rgba(T.color.red, .45) : null);
        else if (m.t === 'ring') ringBox(x, y, x + ww, y + hh, mk, { w: 3, pad: 8 });
        else { X.save(); X.strokeStyle = T.color.red; X.lineWidth = 3; X.lineCap = 'round'; poly([[x, y + hh + 4], [x + ww, y + hh + 3]], eo(mk)); X.stroke(); X.restore(); } }
      X.restore();
      // the source tag sits under the last strip, on the desk: never on the paper
      if (i === p.strips.length - 1) srcTag(p.doc, rx, s.y + h + 44, u, { at: p.strips[0].at + .6, id: sc.id + '.dtag' }); }
    // clock readout
    if (p.clock) { const ck = p.clock, k = ess(seg(u, ck.at, ck.at + (ck.dur ?? 3))), a = ess(seg(u, ck.at - .3, ck.at + .2)), y = ck.y ?? 520;
      const v = lerp(mins(ck.from), mins(ck.to), k); const done = k >= 1;
      txt((ck.label || 'ELAPSED').toUpperCase(), rx, y - 64, { f: 'label', s: 22, w: 500, ls: 4, c: T.color.text2, a, id: sc.id + '.cl' });
      txt(ck.from.replace('.', ':'), rx, y, { f: 'mono', s: 58, w: 500, c: T.color.text, a, id: sc.id + '.c0' });
      const ax = rx + tw(ck.from, { f: 'mono', s: 58, w: 500 }) + 30; line(ax, y - 20, ax + 120 * k, y - 20, rgba(T.color.paper, .6), 2);
      txt(hhmm(v), ax + 150, y, { f: 'mono', s: 58, w: 500, c: done ? T.color.text : T.color.text2, a, id: done ? sc.id + '.c1' : null });
      if (ck.result) txt(ck.result.toUpperCase(), ax + 150 + tw('0:00', { f: 'mono', s: 58 }) + 34, y, { f: 'label', s: 30, w: 600, ls: 3, c: T.color.text, a: ess(seg(u, ck.at + (ck.dur ?? 3), ck.at + (ck.dur ?? 3) + .5)), id: sc.id + '.res' }); }
    // verdict typography
    reset();
    if (p.verdict && u >= p.verdict.at) { const v = p.verdict, k = eoq(seg(u, v.at, v.at + 1.1)), a = ess(seg(u, v.at, v.at + .8)), y = v.y ?? 770, x = rx;
      X.save(); X.beginPath(); X.rect(x - 10, y - 150, W, 175); X.clip(); txt(v.text, x, y + (1 - k) * 60, { f: 'display', s: v.s ?? 128, w: 500, c: T.color.text, id: sc.id + '.v' }); X.restore();
      line(x, y + 26, x + (tw(v.text, { f: 'display', s: v.s ?? 128, w: 500 })) * eo(seg(u, v.at + .5, v.at + 1.2)), y + 26, T.color.red, 2.5);
      if (v.sub) txt(v.sub.toUpperCase(), x, y + 70, { f: 'label', s: 26, w: 500, ls: 5, c: T.color.text2, a: ess(seg(u, v.at + .7, v.at + 1.3)), id: sc.id + '.vs' });
      if (v.date) txt(v.date.toUpperCase(), x, y + 106, { f: 'mono', s: 18, w: 400, ls: 2.5, c: T.color.faint, a: ess(seg(u, v.at + .9, v.at + 1.5)), id: sc.id + '.vd' }); }
    for (const [i, o] of (p.others || []).entries()) { const a = ess(seg(u, o.at, o.at + .6)), y = (o.y ?? 960) + i * 44, x = rx;
      line(x, y - 34, x + 640 * eo(seg(u, o.at, o.at + .7)), y - 34, rgba(T.color.paper, .25), 1);
      txt(o.name, x, y, { f: 'display', s: 32, w: 500, c: T.color.text, a, id: sc.id + '.on' + i });
      txt(o.result.toUpperCase(), x + tw(o.name, { f: 'display', s: 32, w: 500 }) + 24, y, { f: 'label', s: 24, w: 600, ls: 4, c: T.color.text, a, id: sc.id + '.or' + i });
      if (o.date) txt(o.date.toUpperCase(), x + 640, y, { f: 'mono', s: 17, ls: 2, al: 'right', c: T.color.text2, a, id: sc.id + '.od' + i }); }
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .3, id: sc.id + '.slug' });
  },
};
