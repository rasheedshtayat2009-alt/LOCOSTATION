// Timeline: a long horizontal axis the camera tracks along, one event per beat of narration.
// Time scale is piecewise (segments of days at their own px/day) with an honest axis break between them, so a sparse winter and a
// dense July can share one line without lying about order. Events are typed: 'record' (solid chip) or 'claim' (outlined chip, italic quote).
// p: {segments:[{from:'1910-01-20', to:'1910-04-05', px:14}, ...], gap:120, y:640,
//     events:[{date:'1910-01-31', title, sub, kind:'record'|'claim', at, up:true|false, photo:{id, crop, w, rot}}], lead:280}
import { X, W, H, T, clamp, seg, lerp, eo, eio, ess, eoq, rgba, fill, line, txt, tw, desk, grain, edgeA } from '../core.js';
import { Camera } from '../camera.js';
import { apply, reset, print, srcTag, rawCrop, M, S } from './common.js';

const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const day = d => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)) / 864e5;
export const fmtDate = d => `${+d.slice(8, 10)} ${MON[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;

function scale(p) {
  const segs = p.segments, gap = p.gap ?? 140; let x = 0; const S = [];
  for (const s of segs) { const a = day(s.from), b = day(s.to); S.push({ a, b, x0: x, px: s.px }); x += (b - a) * s.px + gap; }
  const X0 = 360;
  return { len: x - gap, X0, at: d => { const v = typeof d === 'string' ? day(d) : d; for (const s of S) if (v <= s.b) return X0 + s.x0 + (Math.max(v, s.a) - s.a) * s.px; const s = S[S.length - 1]; return X0 + s.x0 + (s.b - s.a) * s.px; }, S, gap };
}

export default {
  camera(sc) { const p = sc.p, sc0 = scale(p), lead = p.lead ?? 260;
    if (p.keys) return new Camera(p.keys.map(k => ({ t: k.t, x: sc0.at(k.date) + (k.dx ?? 0), y: H / 2 + (p.camY ?? 0), z: k.z ?? 1 })), { drift: T.motion.drift * .4, seed: 3 });
    const keys = p.events.map(e => ({ t: e.at, x: sc0.at(e.date) + lead, y: H / 2 + (p.camY ?? 0), z: e.z ?? p.z ?? 1 }));
    keys.unshift({ t: 0, x: keys[0].x - 160, y: H / 2 + (p.camY ?? 0), z: (p.z ?? 1) * 1.04 });
    return new Camera(keys, { drift: T.motion.drift * .4, seed: 3 }); },
  events(sc) { return sc.p.events.map(e => ({ t: e.at, k: 'tick' })).concat(sc.p.events.filter(e => e.photo).map(e => ({ t: e.at + .1, k: 'paper' }))); },
  draw(u, sc, cam) {
    const p = sc.p, s = scale(p), y = p.y ?? 620;
    apply(cam, .45); desk(cam.x, H * .4, 1500);
    // far layer: the year, very faint, moving at half speed (depth cue for the track)
    apply(cam, .5); if (p.year) txt(p.year, s.X0 + 200, y - 210, { f: 'display', s: 330, w: 400, c: rgba(T.color.paper, .04) });
    apply(cam, 1);
    // axis with ticks; an axis break between segments
    const k0 = ess(seg(u, 0, .9));
    s.S.forEach((g, i) => { const x0 = s.X0 + g.x0, x1 = x0 + (g.b - g.a) * g.px;
      line(x0, y, lerp(x0, x1, k0), y, rgba(T.color.paper, .5), 1.5);
      for (let d = Math.ceil(g.a); d <= g.b; d++) { const x = x0 + (d - g.a) * g.px; const first = new Date(d * 864e5).getUTCDate() === 1;
        if (g.px >= 30 || first) line(x, y - (first ? 14 : 6), x, y + (first ? 14 : 6), rgba(T.color.paper, first ? .55 : .25), 1);
        if (first) txt(MON[new Date(d * 864e5).getUTCMonth()], x + 8, y + 34, { f: 'mono', s: 15, c: T.color.faint, ls: 2 }); }
      if (i < s.S.length - 1) { const bx = x1 + s.gap / 2; [-9, 9].forEach(o => line(bx + o - 6, y + 12, bx + o + 6, y - 12, rgba(T.color.paper, .45), 1.5)); line(x1, y, bx - 16, y, rgba(T.color.paper, .3), 1.5, [3, 6]); line(bx + 16, y, x1 + s.gap, y, rgba(T.color.paper, .3), 1.5, [3, 6]); } });
    // events
    p.events.forEach((e, i) => { const x = s.at(e.date), k = seg(u, e.at - .15, e.at + .5); if (k <= 0) return; const up = e.up ?? (i % 2 === 0), dir = up ? -1 : 1, claim = e.kind === 'claim';
      const len = (e.len ?? 150) * eo(k); line(x, y, x, y + dir * len, claim ? rgba(T.color.paper, .6) : T.color.paper, 1.5, claim ? [5, 6] : null);
      X.save(); X.beginPath(); X.arc(x, y, 7 * eo(seg(k, 0, .4)), 0, Math.PI * 2); X.fillStyle = e.red ? T.color.red : T.color.paper; X.fill(); X.restore();
      const ty = y + dir * ((e.len ?? 150) + (up ? 22 : 40)), gw = Math.max(tw(e.title, { f: 'display', s: S().heading - 6, w: 500, it: claim }), e.sub ? tw(e.sub.toUpperCase(), { f: 'label', s: 20, w: 500, ls: 2.5 }) : 0),
        a = ess(seg(u, e.at + .05, e.at + .6)) * edgeA(x + 16, up ? ty - 116 : ty - 56, x + 18 + gw, up ? ty + 22 : ty + 88);
      // e.dateLabel: when the record gives only a month ("JULY 1894"), the event sits at a nominal day but the label never claims one
      txt((e.dateLabel || fmtDate(e.date)).toUpperCase(), x + 16, up ? ty - 62 : ty, { f: 'mono', s: 19, w: 500, ls: 2.5, c: e.red ? '#D9575C' : T.color.text2, a, id: sc.id + '.d' + i });
      txt(e.title, x + 16, up ? ty - 18 : ty + 46, { f: 'display', s: S().heading - 6, w: 500, it: claim, c: T.color.text, a, id: sc.id + '.t' + i });
      if (e.sub) txt(e.sub.toUpperCase(), x + 18, up ? ty + 16 : ty + 82, { f: 'label', s: 20, w: 500, ls: 2.5, c: T.color.text2, a, id: sc.id + '.s' + i });
      // category chip: record (solid) / claim (outlined)
      const cy = up ? ty - 98 : ty - 38, cl = claim ? 'CLAIM · ' + (e.by || 'UNVERIFIED') : 'RECORD';
      if (e.chip !== false) { X.save(); X.globalAlpha *= a; if (claim) { X.strokeStyle = T.color.paper; X.lineWidth = 1.2; X.strokeRect(x + 16.5, cy - 15.5, tw(cl, { f: 'mono', s: 14, ls: 2 }) + 18, 22); } else fill(x + 16, cy - 16, tw(cl, { f: 'mono', s: 14, ls: 2 }) + 18, 22, rgba(T.color.paper, .9));
        X.restore(); txt(cl, x + 25, cy + 1, { f: 'mono', s: 14, w: 500, ls: 2, c: claim ? T.color.paper : T.color.ink, a, bg: claim ? T.color.black : T.color.paper, pass: true }); }
      if (e.photo) { const ph = e.photo, kk = eo(seg(u, e.at, e.at + .8)), c = rawCrop(ph.id, ph.crop), pw = ph.w ?? 250;
        const pr = print(ph.id, x + (ph.dx ?? 40) + pw / 2, (up ? y + 210 : y - 230) + (ph.dy ?? 0) + (1 - kk) * 40, pw, { ...c, rot: ph.rot ?? .03, a: kk, elev: .12 });
        if (pr) srcTag(ph.id, x + (ph.dx ?? 40) - pr.b, (up ? y + 210 : y - 230) + (ph.dy ?? 0) + pr.h / 2 + pr.b + 30, u, { at: e.at + .6, id: sc.id + '.pt' + i }); }
    });
    reset();
    if (p.title) txt(p.title.toUpperCase(), M(), M() + 10, { f: 'mono', s: 20, w: 500, ls: 3, c: T.color.text2, a: ess(seg(u, .2, .8)), id: sc.id + '.title' });
  },
};
