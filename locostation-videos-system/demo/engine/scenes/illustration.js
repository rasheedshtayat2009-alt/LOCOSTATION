// Illustrative reconstruction plate: for a moment the record describes but no camera recorded. Real photographs of the real people
// and places (authentic assets, never generated ones) are redrawn by code as a steel-engraving line screen and composed on one plate,
// with optional ink linework for the setting. The result reads at once as a drawing, never as a photograph, and it is labelled
// RECONSTRUCTION · ILLUSTRATION for every frame it is on screen, with the record it rests on and the pictures it was composed from.
// Rules (STYLE.md): never photo-real; only authentic sources of the same people/places; never a document, newspaper or letter;
// never shows an act the record does not describe; one plate per moment, not a sequence of invented scenes.
// p: {plate:{w, h, x, y, rot, title}, layers:[{id, crop, x, y, w, mask:'oval'|'rect'|'soft', spacing, angle, at, dur}],
//     ink:[{t:'line'|'poly'|'rect', pts|x,y,w,h, at, dur, lw}]  (plate-local px, origin top-left of the plate's picture area),
//     caption, basis, label, sources (tag text), tagAt}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, ess, rgba, fill, line, poly, txt, tw, desk, liftShadow, paperTex, grain, qcPanel } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, srcTag, rawCrop, M, S } from './common.js';

// engraving screen of one crop of an asset: parallel ink lines whose weight follows the darkness of the picture (cached)
const EN = {};
function engrave(L, pw) {
  const im = IMG[L.id]; if (!im) return null; const c = rawCrop(L.id, L.crop), sp = L.spacing ?? 5, ang = L.angle ?? -.35;
  const key = [L.id, (L.crop || []).join(','), pw | 0, sp, ang, L.mask || 'soft', L.contrast ?? 1.05, L.gamma ?? 1.35].join(':'); if (EN[key]) return EN[key];
  const w = Math.round(pw), h = Math.round(pw * c.sh / c.sw);
  const tmp = document.createElement('canvas'); tmp.width = w; tmp.height = h; const tx = tmp.getContext('2d');
  tx.filter = 'blur(0.4px)'; tx.drawImage(im, c.sx, c.sy, c.sw, c.sh, 0, 0, w, h); const d = tx.getImageData(0, 0, w, h).data;
  const lumAt = (x, y) => { x = clamp(x, 0, w - 1) | 0; y = clamp(y, 0, h - 1) | 0; const p = (y * w + x) * 4; return (d[p] * .3 + d[p + 1] * .59 + d[p + 2] * .11) / 255; };
  const k = L.contrast ?? 1.05, gm = L.gamma ?? 1.35, dark = (x, y) => Math.pow(clamp((1 - lumAt(x, y) - .5) * k + .5), gm);   // gamma > 1 keeps the lights open, as an engraver leaves the paper
  const fade = (x, y) => { if (L.mask === 'rect') return 1; const nx = (x / w - .5) * 2, ny = (y / h - .5) * 2;
    if (L.mask === 'oval') { const r = Math.hypot(nx, ny); return clamp((1 - r) / .12); } const e = Math.min(x, w - x, y, h - y) / (Math.min(w, h) * .14); return clamp(e) * clamp(e) * (3 - 2 * clamp(e)); };
  const out = document.createElement('canvas'); out.width = w; out.height = h; const o = out.getContext('2d'); o.fillStyle = T.color.ink;
  const ca = Math.cos(ang), sa = Math.sin(ang), R = Math.hypot(w, h) / 2 + sp;
  // pass 1: the main line screen (rows along `ang`), weight ∝ darkness
  for (let j = -R; j <= R; j += sp) { const top = [], bot = [];
    for (let i = -R; i <= R; i += 2) { const x = w / 2 + i * ca - j * sa, y = h / 2 + i * sa + j * ca;
      const inside = x >= 0 && y >= 0 && x < w && y < h, t = inside ? dark(x, y) * fade(x, y) : 0, hw = sp * .44 * t;
      top.push([x + sa * hw, y - ca * hw]); bot.push([x - sa * hw, y + ca * hw]); }
    o.beginPath(); top.forEach((q, i) => i ? o.lineTo(q[0], q[1]) : o.moveTo(q[0], q[1])); for (let i = bot.length - 1; i >= 0; i--) o.lineTo(bot[i][0], bot[i][1]); o.closePath(); o.fill(); }
  // pass 2: cross-hatching only in the deep shadows (the engraver's second cut)
  const c2 = Math.cos(ang + 1.2), s2 = Math.sin(ang + 1.2); o.strokeStyle = T.color.ink; o.lineWidth = .8;
  for (let j = -R; j <= R; j += sp * 1.4) { let on = false; o.beginPath();
    for (let i = -R; i <= R; i += 2) { const x = w / 2 + i * c2 - j * s2, y = h / 2 + i * s2 + j * c2; const ok = x >= 0 && y >= 0 && x < w && y < h && dark(x, y) * fade(x, y) > .72;
      if (ok && !on) { o.moveTo(x, y); on = true; } else if (ok) o.lineTo(x, y); else on = false; }
    o.stroke(); }
  return EN[key] = out;
}

const geo = p => { const pl = p.plate || {}; return { w: pl.w ?? 1040, h: pl.h ?? 700, x: pl.x ?? W / 2, y: pl.y ?? H / 2 + 20, rot: pl.rot ?? -.008 }; };

export default {
  camera(sc) { const g = geo(sc.p); return preset(sc.cam || { move: 'push', focus: [g.x, g.y], z0: 1.0, z1: 1.05 }, sc.dur); },
  events(sc) { return [{ t: .05, k: 'paper' }].concat((sc.p.layers || []).map(L => ({ t: (L.at ?? .3) + .1, k: 'pen', dur: Math.min(1.4, L.dur ?? 1.6) }))); },
  draw(u, sc, cam) {
    const p = sc.p, g = geo(p), b = 34, cap = p.caption ? 70 : 0;
    apply(cam, .4); desk(g.x - 120, g.y - 160, 1400);
    apply(cam, 1);
    const en = eo(seg(u, 0, .8)); X.save(); X.globalAlpha *= ess(seg(u, 0, .4)); X.translate(g.x, g.y + (1 - en) * 40); X.rotate(g.rot * (2 - en));
    const PW = g.w + b * 2, PH = g.h + b * 2 + cap; X.translate(-PW / 2, -PH / 2);
    liftShadow(0, 0, PW, PH, .16, 1); fill(0, 0, PW, PH, '#E2D9C3'); paperTex(0, 0, PW, PH, .8);
    // engraved border: a heavy rule and a hairline, as on a printed plate
    X.strokeStyle = T.color.ink; X.lineWidth = 2.2; X.strokeRect(b - 10, b - 10, g.w + 20, g.h + 20); X.lineWidth = .8; X.strokeRect(b - 4, b - 4, g.w + 8, g.h + 8);
    X.save(); X.beginPath(); X.rect(b, b, g.w, g.h); X.clip(); X.translate(b, b);
    // setting linework first, then the engraved figures; each is revealed by a wipe, as if being cut into the plate
    for (const s of p.ink || []) { const k = seg(u, s.at ?? .2, (s.at ?? .2) + (s.dur ?? .9)); if (k <= 0) continue;
      X.save(); X.strokeStyle = T.color.ink; X.lineWidth = s.lw ?? 1.6; X.lineCap = 'round'; X.globalAlpha *= s.a ?? .85;
      const pts = s.t === 'rect' ? [[s.x, s.y], [s.x + s.w, s.y], [s.x + s.w, s.y + s.h], [s.x, s.y + s.h], [s.x, s.y]] : s.pts; poly(pts, eo(k)); X.stroke(); X.restore(); }
    for (const L of p.layers || []) { const k = seg(u, L.at ?? .3, (L.at ?? .3) + (L.dur ?? 1.6)); if (k <= 0) continue; const e = engrave(L, L.w); if (!e) continue;
      const lw = L.w, lh = lw * e.height / e.width;
      if (L.mask === 'oval') { const ka = ess(seg(k, 0, .25)), cx = L.x + lw / 2, cy = L.y + lh / 2;   // an inset medallion: paper ground and a cut double rule, so it sits on the plate
        X.save(); X.globalAlpha *= ka; X.beginPath(); X.ellipse(cx, cy, lw / 2 + 10, lh / 2 + 10, 0, 0, Math.PI * 2); X.fillStyle = '#E2D9C3'; X.fill();
        X.strokeStyle = T.color.ink; X.lineWidth = 2; X.stroke(); X.beginPath(); X.ellipse(cx, cy, lw / 2 + 4, lh / 2 + 4, 0, 0, Math.PI * 2); X.lineWidth = .8; X.stroke(); X.restore(); }
      X.save(); X.beginPath(); X.rect(L.x, L.y, lw * ess(k), lh); X.clip(); X.globalAlpha *= L.a ?? .95; X.drawImage(e, L.x, L.y, lw, lh); X.restore(); }
    X.restore();
    grain(b, b, g.w, g.h, T.grain.paper);
    if (p.caption) txt(p.caption, PW / 2, b + g.h + 58, { f: 'display', it: true, s: 28, w: 400, al: 'center', c: T.color.ink, a: ess(seg(u, .6, 1.2)), id: sc.id + '.cap', bg: '#E2D9C3' });
    X.restore();
    qcPanel(sc.id + '.plate', g.x - PW / 2, g.y - PH / 2, PW, PH, { layer: 'print' });
    reset();
    // the permanent label, from the first frame the plate is visible: dashed yellow chip + RECONSTRUCTION · ILLUSTRATION, and its basis
    const la = ess(seg(u, 0, .35)); X.save(); X.globalAlpha = la; X.strokeStyle = T.color.yellow; X.lineWidth = 1.5; X.setLineDash([4, 3]); X.strokeRect(M() + .5, M() - 15.5, 9, 18); X.restore();
    txt(p.label || 'RECONSTRUCTION · ILLUSTRATION · NOT A PHOTOGRAPH', M() + 22, M() + 1, { f: 'mono', s: 18, w: 500, ls: 2.5, c: T.color.yellow, a: la, id: sc.id + '.lab', bg: T.color.black, shadow: 10 });
    if (p.basis) txt(p.basis.toUpperCase(), M() + 22, M() + 30, { f: 'mono', s: 15, w: 400, ls: 1.5, c: T.color.text2, a: la, id: sc.id + '.basis', bg: T.color.black, shadow: 10 });
    srcTag(null, M(), H - M() + 30, u, { at: p.tagAt ?? .6, text: 'Composed for this film from: ' + (p.sources || (p.layers || []).map(L => L.id).join(', ')), status: 'reconstruction', id: sc.id + '.tag' });
  },
};
