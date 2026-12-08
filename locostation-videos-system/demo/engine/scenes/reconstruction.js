// Environment reconstruction: a schematic drawn line by line in paper hairlines on charcoal (no textures, no invented detail),
// permanently labelled RECONSTRUCTION · SCHEMATIC so it can never be mistaken for evidence. Shapes are data:
// {t:'line'|'rect'|'poly'|'hatch'|'dash'|'label'|'pin', pts|x,y,w,h, at, dur, c:'paper'|'faint'|'red', text, al, s}
// p: {shapes:[...], label:'RECONSTRUCTION · SCHEMATIC · NOT TO SCALE', basis:'BASED ON …', title, grid:true}
import { X, W, H, T, clamp, seg, lerp, eo, ess, rgba, fill, line, rect, poly, txt, tw, ring, grain } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, M, S } from './common.js';

const col = c => c === 'red' ? T.color.red : c === 'faint' ? rgba(T.color.paper, .28) : c === 'dim' ? rgba(T.color.paper, .5) : T.color.paper;

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', focus: [W / 2, H / 2], z0: 1, z1: 1.06 }, sc.dur); },
  events(sc) { return sc.p.shapes.filter(s => s.t === 'dash' || s.t === 'pin').map(s => ({ t: s.at ?? 0, k: 'pen' })).concat([{ t: .1, k: 'draw', dur: 1.5 }]); },
  draw(u, sc, cam) {
    const p = sc.p;
    fill(0, 0, W, H, T.color.charcoal);
    const g = X.createRadialGradient(W * .45, H * .4, 0, W * .45, H * .4, W * .7); g.addColorStop(0, 'rgba(232,223,202,0.05)'); g.addColorStop(1, 'rgba(0,0,0,0.25)'); X.fillStyle = g; X.fillRect(0, 0, W, H);
    apply(cam, .8);
    if (p.grid !== false) { X.save(); X.globalAlpha = .5 * ess(seg(u, 0, .6)); for (let x = -200; x < W + 200; x += 60) line(x, -200, x, H + 200, rgba(T.color.paper, .035), 1); for (let y = -200; y < H + 200; y += 60) line(-200, y, W + 200, y, rgba(T.color.paper, .035), 1); X.restore(); }
    apply(cam, 1);
    for (const s of p.shapes) {
      const a = s.at ?? 0, k = seg(u, a, a + (s.dur ?? .8)); if (k <= 0) continue; const c = col(s.c), lw = s.lw ?? (s.c === 'faint' ? 1 : 2);
      X.save(); X.strokeStyle = c; X.lineWidth = lw; X.lineCap = 'round'; X.lineJoin = 'round';
      if (s.t === 'line' || s.t === 'poly') { if (s.dashed) X.setLineDash([8, 8]); poly(s.pts, eo(k)); X.stroke(); }
      else if (s.t === 'rect' || s.t === 'dash') { if (s.t === 'dash') X.setLineDash([10, 8]); const { x, y, w, h } = s; poly([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], eo(k)); X.stroke();
        if (s.fill) { X.globalAlpha = ess(seg(k, .6, 1)) * (s.fillA ?? .18); X.fillStyle = c; X.fillRect(x, y, w, h); } }
      else if (s.t === 'hatch') { const { x, y, w, h } = s, step = s.step ?? 16; X.beginPath(); X.rect(x, y, w * eo(k), h); X.clip(); X.strokeStyle = rgba(T.color.paper, s.a ?? .16); X.lineWidth = 1;
        for (let i = -h; i < w; i += step) { X.beginPath(); X.moveTo(x + i, y + h); X.lineTo(x + i + h, y); X.stroke(); } }
      else if (s.t === 'pin') { ring(s.x, s.y, s.r ?? 26, s.r ?? 26, k, { c }); }
      X.restore();
      if (s.t === 'label') { const al = s.al || 'left', st = s.style || 'label';
        txt(st === 'mono' ? s.text.toUpperCase() : s.text.toUpperCase(), s.x, s.y, { f: st === 'mono' ? 'mono' : 'label', s: s.s ?? 20, w: 500, ls: st === 'mono' ? 2 : 3, al, c: s.c === 'red' ? T.color.red_text : s.c === 'faint' ? T.color.text2 : T.color.text, a: ess(k), id: sc.id + '.' + s.text.slice(0, 10), bg: T.color.charcoal }); }
    }
    reset();
    grain(0, 0, W, H, .05);
    // the permanent label: a dashed yellow chip + RECONSTRUCTION, top left; the basis (what the drawing rests on) under it
    const la = ess(seg(u, .1, .6)); X.save(); X.globalAlpha = la; X.strokeStyle = T.color.yellow; X.lineWidth = 1.5; X.setLineDash([4, 3]); X.strokeRect(M() + .5, M() - 15.5, 9, 18); X.restore();
    txt((p.label || 'RECONSTRUCTION · SCHEMATIC · NOT TO SCALE'), M() + 22, M() + 1, { f: 'mono', s: 18, w: 500, ls: 2.5, c: T.color.yellow, a: la, id: sc.id + '.lab', bg: T.color.charcoal });
    if (p.basis) txt(p.basis.toUpperCase(), M() + 22, M() + 30, { f: 'mono', s: 15, w: 400, ls: 1.5, c: T.color.text2, a: la, id: sc.id + '.basis', bg: T.color.charcoal });
    if (p.title) txt(p.title, M(), H - M() - 10, { f: 'display', s: 44, w: 500, c: T.color.text, a: ess(seg(u, .3, .9)), id: sc.id + '.title', bg: T.color.charcoal });
  },
};
