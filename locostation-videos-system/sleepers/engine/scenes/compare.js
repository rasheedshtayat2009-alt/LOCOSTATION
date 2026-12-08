// Fact vs claim: two sheets on the desk, one per category of knowledge, each with its chip (solid = on the record, outlined =
// reported / untested). Items rise in as the voice reaches them, each with its source in small mono. A red link marks the point where
// the two disagree; a footer says where the matter stands. Category words are data — the module never decides what is true.
// p: {left:{chip, head, items:[{text, src, at}]}, right:{chip, head, items}, link:{from:[i], to:[j], at, label}, footer:[{text, at, kind:'mono'|'display'}], slug}
import { X, W, H, T, clamp, seg, lerp, eo, eoq, ess, rgba, fill, line, txt, tw, wrap, desk, liftShadow, paperTex, grain, qcPanel } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, slug, M } from './common.js';

function sheet(sc, side, col, x, y, w, h, u) {
  const k = eoq(seg(u, col.at ?? 0, (col.at ?? 0) + .8)); if (k <= 0) return [];
  X.save(); X.translate(x + (1 - k) * (side === 'left' ? -60 : 60), y); X.rotate(side === 'left' ? -.008 : .01); X.globalAlpha = k;
  liftShadow(0, 0, w, h, .1, 1); fill(0, 0, w, h, '#1F2226'); paperTex(0, 0, w, h, .25);
  X.strokeStyle = rgba(T.color.paper, .14); X.lineWidth = 1; X.strokeRect(.5, .5, w - 1, h - 1);
  const solid = col.style !== 'outline', cw = tw(col.chip, { f: 'mono', s: 15, ls: 2.5 }) + 22;
  if (solid) fill(40, 44, cw, 26, T.color.paper); else { X.strokeStyle = T.color.paper; X.lineWidth = 1.4; X.setLineDash([5, 4]); X.strokeRect(40.5, 44.5, cw, 26); X.setLineDash([]); }
  txt(col.chip, 51, 63, { f: 'mono', s: 15, w: 500, ls: 2.5, c: solid ? T.color.ink : T.color.paper, id: sc.id + '.' + side + '.chip', bg: solid ? T.color.paper : '#1F2226' });
  txt(col.head.toUpperCase(), 40, 118, { f: 'label', s: 26, w: 600, ls: 4, c: T.color.text, id: sc.id + '.' + side + '.h', bg: '#1F2226' });
  line(40, 140, w - 40, 140, rgba(T.color.paper, .3), 1);
  const anchors = []; let yy = 196;
  for (const [i, it] of col.items.entries()) { const a = ess(seg(u, it.at, it.at + .6)); const L = wrap(it.text, w - 80, { f: 'display', s: 31, w: 500 });
    L.forEach((l, j) => { X.save(); X.beginPath(); X.rect(30, yy + j * 40 - 34, w, 44); X.clip(); txt(l, 40, yy + j * 40 + (1 - eoq(seg(u, it.at, it.at + .7))) * 30, { f: 'display', s: 31, w: 500, c: T.color.text, a, id: sc.id + '.' + side + i + ':' + j, bg: '#1F2226' }); X.restore(); });
    const sy = yy + L.length * 40 - 6; if (it.src) txt(it.src.toUpperCase(), 40, sy, { f: 'mono', s: 15, ls: 1.5, c: T.color.text2, a: ess(seg(u, it.at + .3, it.at + .9)), id: sc.id + '.' + side + i + 's', bg: '#1F2226' });
    const m = X.getTransform(); anchors.push([m.a * (side === 'left' ? w : 0) + m.c * (yy - 12) + m.e, m.b * (side === 'left' ? w : 0) + m.d * (yy - 12) + m.f]);
    yy = sy + 62; }
  X.restore(); qcPanel(sc.id + '.' + side, x, y, w, h, { layer: 'panel', allowText: true });
  return anchors;
}

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.035 }, sc.dur); },
  events(sc) { const p = sc.p, ev = [{ t: p.left.at ?? 0, k: 'paper' }, { t: p.right.at ?? .3, k: 'paper' }];
    for (const it of [...p.left.items, ...p.right.items]) ev.push({ t: it.at, k: 'tick' }); if (p.link) ev.push({ t: p.link.at, k: 'pen' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, w = p.w ?? 760, h = p.h ?? 560, y = p.y ?? 150, gap = p.gap ?? 110, xl = (W - w * 2 - gap) / 2, xr = xl + w + gap;
    apply(cam, .5); desk(W / 2, H * .35, 1500);
    apply(cam, 1);
    const A = sheet(sc, 'left', { style: 'solid', ...p.left }, xl, y, w, h, u), B = sheet(sc, 'right', { style: 'outline', ...p.right }, xr, y, w, h, u);
    if (p.link && A[p.link.from] && B[p.link.to]) { const k = eo(seg(u, p.link.at, p.link.at + .8)); const a = A[p.link.from], b = B[p.link.to]; reset();
      X.save(); X.strokeStyle = T.color.red; X.lineWidth = 3; X.lineCap = 'round'; X.beginPath(); X.moveTo(a[0] - 18, a[1]); X.lineTo(lerp(a[0] - 18, b[0] + 18, k), lerp(a[1], b[1], k)); X.stroke();
      if (k > .98) { [a[0] - 18, b[0] + 18].forEach((xx, i) => { X.beginPath(); X.arc(xx, i ? b[1] : a[1], 5, 0, Math.PI * 2); X.fillStyle = T.color.red; X.fill(); }); } X.restore();
      if (p.link.label) { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 - 18; txt(p.link.label.toUpperCase(), mx, my, { f: 'mono', s: 15, w: 500, ls: 2, al: 'center', c: '#E0676C', a: ess(seg(u, p.link.at + .5, p.link.at + 1)), id: sc.id + '.link', shadow: 8 }); } }
    reset();
    for (const [i, f] of (p.footer || []).entries()) { if (u < f.at) continue; const a = ess(seg(u, f.at, f.at + .7)), fy = f.y ?? (y + h + 90 + i * 64);
      if (f.kind === 'display') { X.save(); X.beginPath(); X.rect(0, fy - 60, W, 76); X.clip(); txt(f.text, W / 2, fy + (1 - eoq(seg(u, f.at, f.at + .9))) * 50, { f: 'display', s: f.s ?? 54, w: 500, al: 'center', c: T.color.text, id: sc.id + '.f' + i }); X.restore(); }
      else txt(f.text.toUpperCase(), W / 2, fy, { f: 'mono', s: f.s ?? 18, w: 500, ls: 2.5, al: 'center', c: T.color.text2, a, id: sc.id + '.f' + i }); }
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .3, id: sc.id + '.slug' });
  },
};
