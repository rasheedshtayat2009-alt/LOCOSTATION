// Document reveal + Newspaper reveal. A real scan lies on the desk; the camera moves between regions given in the scan's own pixels,
// and the marks (yellow highlight wipe, red evidence ring, red underline, leader + caption) are drawn on the paper itself, so they
// stay locked to the words through every move. The push is capped so the scan is never shown beyond its real resolution.
// p: {doc, crop, place:{x,y,w,rot}, enter:{type:'slide'|'rise'|'drop'|'none', at, from}, under:[{id,crop,dx,dy,w,rot}],
//     shots:[{t, box|'all', fill, z}], marks:[{t:'hl'|'ring'|'under'|'leader'|'bracket', box, at, c, label, sub, side, dx, dy}],
//     spot:{box, at, a}, caption:{title, sub, at, al}, tagAt}
import { X, W, H, T, IMG, META, clamp, seg, lerp, eo, eio, ess, eoq, hash, desk, fill, rgba, highlight, ring, ringBox, poly, line, txt, tw, paperObj, liftShadow, leader } from '../core.js';
import { Camera } from '../camera.js';
import { apply, reset, srcTag, rawBox, rawCrop, statement, slug, print, namePlate, M } from './common.js';

export function placeOf(sc) {
  const p = sc.p, c = rawCrop(p.doc, p.crop), pl = p.place || {}, w = pl.w ?? 980, k = w / c.sw, h = c.sh * k, x = pl.x ?? W / 2, y = pl.y ?? H / 2, r = pl.rot ?? -.012;
  const cs = Math.cos(r), sn = Math.sin(r);
  return { ...c, w, h, k, x, y, r, map: (ax, ay) => { const lx = (ax - c.sx) * k - w / 2, ly = (ay - c.sy) * k - h / 2; return [x + lx * cs - ly * sn, y + lx * sn + ly * cs]; },
    local: (ax, ay) => [(ax - c.sx) * k, (ay - c.sy) * k] };
}
export function zmax(id, g) { const m = META[id] || {}; return Math.min(T.motion.push_doc_max, (m.max_scale || 1.5) * (m.src_per_px || 1) / g.k); }
export function shotKeys(id, g, shots, dflt = 'all') {
  const zm = zmax(id, g);
  return (shots && shots.length ? shots : [{ t: 0, box: dflt }]).map(s => {
    if (!s.box || s.box === 'all') return { t: s.t, x: s.x ?? W / 2, y: s.y ?? H / 2, z: s.z ?? 1 };
    const b = rawBox(id, s.box), [cx, cy] = g.map(b[0] + b[2] / 2, b[1] + b[3] / 2), bw = b[2] * g.k, bh = b[3] * g.k;
    const z = s.z ?? clamp(Math.min(W * (s.fill ?? .62) / bw, H * (s.fillH ?? .7) / bh), 1, zm);
    return { t: s.t, x: cx + (s.dx || 0), y: cy + (s.dy || 0), z: Math.min(z, zm) };
  });
}

function enterK(p, u) { const e = p.enter || {}, a = e.at ?? 0; return e.type === 'none' ? 1 : eoq(seg(u, a, a + (e.dur ?? 1.1))); }

function marks(sc, g, u) {
  const p = sc.p;
  for (const m of p.marks || []) {
    const k = seg(u, m.at ?? 0, (m.at ?? 0) + (m.dur ?? (m.t === 'hl' ? T.motion.highlight : T.motion.draw_ring)));
    if (k <= 0) continue; const b = rawBox(p.doc, m.box); const [x, y] = g.local(b[0], b[1]), w = b[2] * g.k, h = b[3] * g.k;
    if (m.t === 'hl') highlight(x, y - 2, w, h + 4, k, m.c === 'red' ? rgba(T.color.red, .5) : null);
    else if (m.t === 'ring') { const pad = m.pad ?? 14; ringBox(x, y, x + w, y + h, k, { w: m.w || 3.2, pad }); }
    else if (m.t === 'under') { X.save(); X.strokeStyle = T.color.red; X.lineWidth = m.w || 3; X.lineCap = 'round'; const pts = []; for (let i = 0; i <= 24; i++) pts.push([x + w * i / 24, y + h + 5 + Math.sin(i * 1.7 + (m.seed || 0)) * 1.4]); poly(pts, eo(k)); X.stroke(); X.restore(); }
    else if (m.t === 'bracket') { X.save(); X.strokeStyle = m.c === 'paper' ? T.color.paper : T.color.red; X.lineWidth = 3; const xx = x - 18; poly([[xx + 10, y], [xx, y], [xx, y + h], [xx + 10, y + h]], eo(k)); X.stroke(); X.restore(); }
  }
}

function leaders(sc, g, u, cam) {   // leaders are drawn in screen space from the mark's screen point, so the caption stays upright and readable
  const p = sc.p;
  for (const m of p.marks || []) { if (m.t !== 'leader') continue; const k = seg(u, m.at ?? 0, (m.at ?? 0) + 1.1); if (k <= 0) continue;
    const b = rawBox(p.doc, m.box), [wx, wy] = g.map(b[0] + b[2] * (m.ax ?? .5), b[1] + b[3] * (m.ay ?? .5));
    const z = cam.z, sx = (wx - cam.x) * z + W / 2, sy = (wy - cam.y) * z + H / 2;
    const ex = clamp(sx + (m.dx ?? 160), M(), W - M()), ey = clamp(sy + (m.dy ?? -120), M() + 40, H - M());
    X.save(); X.strokeStyle = T.color.red; X.lineWidth = 2; X.globalAlpha = 1; X.beginPath(); X.arc(sx, sy, 5 * eo(seg(k, 0, .3)), 0, Math.PI * 2); X.fillStyle = T.color.red; X.fill(); X.restore();
    leader(sx, sy, ex, ey, k, m.label, { side: m.side || ((m.dx ?? 160) >= 0 ? 1 : -1), sub: m.sub, id: sc.id + '.ld' + (m.label || '').slice(0, 6), s: 26 });
  }
}

export function drawPaper(sc, g, u, cam, o = {}) {
  const p = sc.p, ek = enterK(p, u), e = p.enter || {};
  // papers underneath (a file's other pages): drawn first, slightly behind
  apply(cam, .94);
  for (const un of p.under || []) { const c = rawCrop(un.id, un.crop), w = un.w ?? g.w * .9; X.save(); X.translate(g.x + (un.dx ?? -60), g.y + (un.dy ?? 30)); X.rotate(un.rot ?? .03); paperObj(un.id, -w / 2, -w * c.sh / c.sw / 2, w, { ...c, a: ess(seg(u, 0, .6)) * (un.a ?? 1), qid: sc.id + '.under' }); X.restore(); }
  apply(cam, 1);
  let ox = 0, oy = 0, rr = 0;
  if (e.type === 'slide') { const d = e.from === 'left' ? -1 : 1; ox = d * (1 - ek) * W * .55; rr = d * (1 - ek) * .06; }
  else if (e.type === 'rise') { oy = (1 - ek) * H * .75; rr = (1 - ek) * -.05; }
  else if (e.type === 'drop') { oy = -(1 - ek) * 40; }
  const lift = e.type === 'drop' ? (1 - ek) * .5 : (1 - ek) * .12;
  X.save(); X.translate(g.x + ox, g.y + oy); X.rotate(g.r + rr); X.translate(-g.w / 2, -g.h / 2);
  if (e.type === 'drop') { const s = 1 + (1 - ek) * .04; X.translate(g.w / 2, g.h / 2); X.scale(s, s); X.translate(-g.w / 2, -g.h / 2); }
  const res = paperObj(p.doc, 0, 0, g.w, { sx: g.sx, sy: g.sy, sw: g.sw, sh: g.sh, elev: .05 + lift, qid: sc.id + '.paper', tagged: true, a: e.type === 'drop' ? ess(seg(u, e.at ?? 0, (e.at ?? 0) + .25)) : 1 });
  marks(sc, g, u);
  // spotlight: darken all but one region (the newspaper's column, the line that matters)
  if (p.spot) { const k = ess(seg(u, p.spot.at ?? 0, (p.spot.at ?? 0) + .8)); if (k > 0) { const b = rawBox(p.doc, p.spot.box); const [x, y] = g.local(b[0], b[1]), pad = p.spot.pad ?? 18;
    X.save(); X.beginPath(); X.rect(-4000, -4000, 8000 + g.w, 8000 + g.h); X.rect(x - pad, y - pad, b[2] * g.k + pad * 2, b[3] * g.k + pad * 2); X.fillStyle = rgba(T.color.black, (p.spot.a ?? .6) * k); X.fill('evenodd'); X.restore(); } }
  X.restore();
  return res;
}

export default {
  camera(sc) { const g = placeOf(sc); return new Camera(shotKeys(sc.p.doc, g, sc.p.shots), { drift: sc.p.drift ?? T.motion.drift * .5, seed: sc.t0 }); },
  events(sc) { const p = sc.p, ev = []; if ((p.enter || {}).type !== 'none') ev.push({ t: (p.enter || {}).at ?? 0, k: (p.enter || {}).type === 'drop' ? 'paperdrop' : 'paper' });
    for (const m of p.marks || []) ev.push({ t: m.at ?? 0, k: m.t === 'hl' ? 'marker' : m.t === 'leader' ? 'tick' : 'pen' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, g = placeOf(sc);
    apply(cam, .5); desk(g.x - 220, g.y - 260, 1500);
    // other material on the desk (a portrait beside the document): drawn first, it lies under the paper's edge
    for (const [i, pr] of (p.prints || []).entries()) { const k = eo(seg(u, pr.at ?? 0, (pr.at ?? 0) + .8)); if (k <= 0) continue; apply(cam, pr.depth ?? .96); const c = rawCrop(pr.id, pr.crop);
      print(pr.id, pr.x + (1 - k) * -70, pr.y, pr.w, { ...c, rot: pr.rot ?? -.03, a: k, elev: .1, caption: pr.caption }); }
    drawPaper(sc, g, u, cam);
    reset(); leaders(sc, g, u, cam);
    // provenance tags: screen-fixed, lower left (the paper's own corner is often out of frame when the camera is close)
    srcTag(p.doc, M(), H - M() + 30, u, { at: p.tagAt ?? .9, id: sc.id + '.tag' });
    for (const [i, pr] of (p.prints || []).entries()) srcTag(pr.id, M(), H - M() + 2, u, { at: (pr.at ?? 0) + .6, id: sc.id + '.ptag' + i });
    // a name over a lit page needs a ground: a soft dark pool under the plate (an ellipse of shade, never a box), in and out with the name
    if (p.name && !(p.nameOut != null && u > p.nameOut + .4)) { const na = p.nameAt ?? .5, ka = ess(seg(u, na - .15, na + .35)) * (p.nameOut != null ? 1 - ess(seg(u, p.nameOut, p.nameOut + .4)) : 1);
      if (ka > 0) { const cx = (p.nameAl === 'right' ? W - M() - 260 : M() + 260), cy = (p.nameY ?? H - M() - 80) + 10;
        X.save(); X.translate(cx, cy); X.scale(2.4, 1); const g = X.createRadialGradient(0, 0, 0, 0, 0, 300);
        g.addColorStop(0, `rgba(14,16,19,${.9 * ka})`); g.addColorStop(.55, `rgba(14,16,19,${.72 * ka})`); g.addColorStop(1, 'rgba(14,16,19,0)');
        X.fillStyle = g; X.fillRect(-300, -300, 600, 600); X.restore(); } }
    if (p.name && !(p.nameOut != null && u > p.nameOut + .4)) X.save(), X.globalAlpha = p.nameOut != null ? 1 - ess(seg(u, p.nameOut, p.nameOut + .4)) : 1, namePlate(p.name, p.role, u, { at: p.nameAt ?? .5, x: p.nameX ?? M(), y: p.nameY ?? H - M() - 80, al: p.nameAl || 'left', id: sc.id + '.name', shadow: 14 }), X.restore();
    if (p.caption) statement([p.caption.title], p.caption.x ?? M(), p.caption.y ?? H - M() - 20, u, { at: p.caption.at ?? 1, s: p.caption.s || 40, id: sc.id + '.cap', shadow: 14, al: p.caption.al });
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .4, id: sc.id + '.slug' });
  },
};
