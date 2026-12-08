// Rasheed History · atlas map (map scene with p.look = "atlas").
// A real, recognisable map — Natural Earth land, water, relief, rivers, borders, roads, or OpenStreetMap streets — baked offline by
// tools/mapbake.py into assets/atlas_<id>.png (+ .json: reference labels, highlight outlines, honesty note), laid on a gently tilted
// plane under the shared camera, lit like paper on the desk. Everything the story adds is drawn here each frame, upright and sharp:
// highlighted state/country (red wash + red outline drawn on), story places (red marker, ink name), routes (red, drawn on),
// evidence rings, reference labels (countries, states, cities, lakes, streets; collision-checked once), a scale bar and the note.
// p: {look:'atlas', view, ppd, span, tilt:[a0,a1], year, keys:[{t,lon,lat,z}], atlas:{...bake options, hide:[names]},
//     highlight:[{name, t, out}]  — an AREA (state, country) and only when the narration names that area,
//     places:[{name, at, t, kind:'city'|'point'|'sea'|'note', side, dy, sub, s, ring, focus}]  — t is the cue of the word that names
//       the place ("@L88:lima"): the marker lands on the word. ring: true draws the red ring snugly round the marker and its name
//       (+ sub) just after; focus: z moves the camera onto the place as it is named (z = zoom there, true = keep the zoom).
//       A city named inside a state ("Lima, Ohio") is marked as the city only: the state is never washed for it (tools/mapsay.py).
//     routes:[{id, pts, style:'dash'|'solid', t, dur, from, to, ship:{name, sub, side, ldy}}], rings:[{at, t, label, sub, side}], slug, refAt}
import { X, W, H, T, clamp, seg, lerp, eo, ess, rgba, fill, txt, tw, font, ringBox, poly, grain } from '../core.js';
import { Camera } from '../camera.js';
import { slug } from './common.js';

const TEX = {}, META = {};
const INK = '#1F1C17', INK2 = '#4A4337', HALO = 'rgba(244,238,224,0.92)', RED = () => T.color.red;

function geo(sc) {
  const p = sc.p, [lo0, lo1, la0, la1] = p.view, cz = Math.cos((la0 + la1) / 2 * Math.PI / 180), ppd = p.ppd;
  const TW = Math.round((lo1 - lo0) * cz * ppd), TH = Math.round((la1 - la0) * ppd);
  return { lo0, lo1, la0, la1, cz, ppd, TW, TH, k0: W / ((p.span ?? (lo1 - lo0)) * cz * ppd), P: (lo, la) => [(lo - lo0) * cz * ppd, (la1 - la) * ppd] };
}
function projector(g, cam, tilt) {
  const k = g.k0 * cam.z, th = tilt * Math.PI / 180, sn = Math.sin(th), cs = Math.cos(th), py = H * .56, FL = 2600;
  const S = (tx, ty) => { const fx = (tx - cam.x) * k + W / 2, fy = (ty - cam.y) * k + H / 2, dy = fy - py, s = FL / (FL - dy * sn); return [W / 2 + (fx - W / 2) * s, py + dy * cs * s, s]; };
  return { k, sn, cs, S, LL: (lo, la) => { const [a, b] = g.P(lo, la); return S(a, b); } };
}
const tiltAt = (sc, u) => { const tl = sc.p.tilt || [20, 24]; return lerp(tl[0], tl[1] ?? tl[0], ess(clamp(u / sc.dur))); };

// text with a paper halo (cartographic), registered for QC through txt()
// each label is drawn once (halo, then ink) into its own small canvas and composited with one alpha: a fading label stays solid ink
// on its halo instead of turning hollow
const LC = new Map();
function labImg(s, o) {
  const hw = o.hw ?? 6, key = s + '|' + [o.f, o.s, o.w, o.it, o.ls, o.c, o.halo, hw].join(','); let e = LC.get(key); if (e) return e;
  const w0 = tw(s, o), c = document.createElement('canvas'); c.width = Math.ceil(w0 + hw * 2 + 12); c.height = Math.ceil(o.s * 1.6 + hw * 2);
  const x = c.getContext('2d'), bx = hw + 6, by = hw + o.s * 1.1; x.font = font(o); x.letterSpacing = (o.ls || 0) + 'px'; x.textBaseline = 'alphabetic'; x.lineJoin = 'round';
  x.strokeStyle = o.halo || HALO; x.lineWidth = hw; x.strokeText(s, bx, by); x.fillStyle = o.c || INK; x.fillText(s, bx, by);
  e = { c, bx, by, w: w0 }; LC.set(key, e); return e;
}
function lab(s, x, y, o) {
  const a = o.a ?? 1; if (a <= 0.003) return 0; const e = labImg(s, o), al = o.al || 'left', x0 = al === 'center' ? x - e.w / 2 : al === 'right' ? x - e.w : x;
  X.save(); X.globalAlpha *= a; X.drawImage(e.c, x0 - e.bx, y - e.by); X.restore();
  txt(s, x, y, { ...o, edge: false, c: 'rgba(0,0,0,0)', a: a > .5 ? 1 : 0 });          // registers the label for QC/readcheck; draws nothing
  return e.w;
}
function rlab(s, x, y, ang, o) { X.save(); X.translate(x, y); X.rotate(ang); lab(s, 0, 0, { ...o, al: 'center' }); X.restore(); }

function densify(pts, n = 24) { const o = []; for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < n; j++) o.push([lerp(pts[i][0], pts[i + 1][0], j / n), lerp(pts[i][1], pts[i + 1][1], j / n)]); o.push(pts[pts.length - 1]); return o; }
function along(pts, k) { let L = 0; const d = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); d.push(l); L += l; }
  let r = L * clamp(k); for (let i = 1; i < pts.length; i++) { if (r <= d[i - 1]) { const f = r / d[i - 1]; return [lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f), i]; } r -= d[i - 1]; } const q = pts[pts.length - 1]; return [q[0], q[1], pts.length - 1]; }
const routeK = (r, u) => lerp(r.from ?? 0, r.to ?? 1, ess(seg(u, r.t ?? 0, (r.t ?? 0) + (r.dur ?? 3))));

// label styles for the reference layer
const REF = {
  country: { f: 'display', s: 34, w: 600, ls: 9, c: '#5B5244', caps: true, hw: 7 },
  state: { f: 'label', s: 20, w: 500, ls: 5, c: '#7A6E5C', caps: true, hw: 5 },
  city: { f: 'label', s: 21, w: 500, ls: 1.5, c: '#3A342B', hw: 5 },
  water: { f: 'display', s: 24, w: 400, it: true, ls: 2, c: '#45626F', hw: 5, halo: 'rgba(190,206,211,0.85)' },
  street: { f: 'label', s: 17, w: 500, ls: 1.2, c: '#5A5246', hw: 5, halo: 'rgba(252,248,238,0.95)' },
};
const PRI = { water: 1, country: 0, state: 2, city: 3, street: 3 };
const boxOf = (s, x, y, o, al = 'left') => { const w = tw(s, o), h = o.s; const x0 = al === 'center' ? x - w / 2 : al === 'right' ? x - w : x; return [x0 - 6, y - h * .85 - 4, x0 + w + 6, y + h * .3 + 4]; };
const hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

// choose the reference labels once, at the widest camera of the scene (the most crowded view), so nothing pops during a move
function chooseRefs(sc, g) {
  const p = sc.p, M = META[sc.id], keys = p.keys, kz = keys.reduce((a, b) => (b.z ?? 1) < (a.z ?? 1) ? b : a), cam = sc.camera.at(kz.t), P = projector(g, cam, tiltAt(sc, kz.t));
  const kc = keys.reduce((a, b) => (b.z ?? 1) > (a.z ?? 1) ? b : a), P2 = projector(g, sc.camera.at(kc.t), tiltAt(sc, kc.t));   // closest framing: street names must stay on screen there too
  const taken = [], hide = new Set((p.atlas?.hide || []).map(s => s.toLowerCase())), story = new Set();
  for (const pl of p.places || []) { story.add(pl.name.toLowerCase()); const q = P.LL(pl.at[0], pl.at[1]); const side = pl.side ?? 1, o = { f: 'label', s: pl.s ?? 30, w: 600, ls: 2 };
    const nb = boxOf(pl.name.toUpperCase(), q[0] + side * 18, q[1] + 10 + (pl.dy ?? 0), o, side > 0 ? 'left' : 'right'); taken.push(nb); taken.push([q[0] - 14, q[1] - 14, q[0] + 14, q[1] + 14]);
    if (pl.sub) taken.push([nb[0], nb[3], nb[2], nb[3] + 26]);
    // a ringed place keeps the whole ring clear: no reference name may sit under or across the red stroke
    if (pl.ring) { const x0 = Math.min(nb[0], q[0] - 14), x1 = Math.max(nb[2], q[0] + 14), y0 = Math.min(nb[1], q[1] - 14), y1 = nb[3] + (pl.sub ? 26 : 0), hw = (x1 - x0) / 2 + 12, hh = (y1 - y0) / 2 + 10;
      const ry = Math.max(hh * 1.36, hh + 10) * 1.08, rx = Math.max(hw / Math.sqrt(1 - (hh / ry) ** 2), ry * .9) * 1.08; taken.push([(x0 + x1) / 2 - rx - 8, (y0 + y1) / 2 - ry - 8, (x0 + x1) / 2 + rx + 8, (y0 + y1) / 2 + ry + 8]); } }
  for (const h of p.highlight || []) story.add(h.name.toLowerCase());
  const out = [], L = (M.labels || []).slice().sort((a, b) => (PRI[a.kind] - PRI[b.kind]) || (a.rank - b.rank) || ((b.len || 0) - (a.len || 0)));
  for (const l of L) {
    const nm = l.name; if (hide.has(nm.toLowerCase()) || story.has(nm.toLowerCase())) continue;
    const st = REF[l.kind], s = st.caps ? nm.toUpperCase() : nm, q = P.LL(l.at[0], l.at[1]);
    if (l.kind !== 'street' && (q[0] < 60 || q[0] > W - 60 || q[1] < H * .2 || q[1] > H - 50)) continue;
    let b;
    if (l.kind === 'city') b = boxOf(s, q[0] + 10, q[1] + 7, st); else b = boxOf(s, q[0], q[1] + st.s * .3, st, 'center');
    if (l.kind === 'street') { let ok = null; for (const al of l.alts || [{ at: l.at, dir: l.dir }]) { const q2 = P.LL(al.at[0], al.at[1]), w = tw(s, st), r = Math.max(w / 2, 14) + 4;
        const bb = [q2[0] - r, q2[1] - r * .6, q2[0] + r, q2[1] + r * .6], q3 = P2.LL(al.at[0], al.at[1]);
        if (q2[0] < 80 || q2[0] > W - 80 || q2[1] < H * .2 || q2[1] > H - 60 || q3[0] < r + 40 || q3[0] > W - r - 40 || q3[1] < H * .22 || q3[1] > H - 60 || taken.some(t => hit(t, bb))) continue; ok = bb; l._at = al.at; l._dir = al.dir; break; }
      if (!ok) continue; b = ok; }
    const em = l.kind === 'country' || l.kind === 'state' ? 120 : 24;      // big area names only where most of their area is in frame
    if (b[0] < em || b[2] > W - em || taken.some(t => hit(t, b))) continue;
    taken.push(b); out.push(l); if (out.length > 34) break;
  }
  return out;
}

export default {
  async load(sc) {
    const k = 'atlas_' + sc.id;
    if (!TEX[k]) TEX[k] = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('atlas texture missing: assets/' + k + '.png (run tools/mapbake.py)')); i.src = 'assets/' + k + '.png'; });
    META[sc.id] = await (await fetch('assets/' + k + '.json')).json();
    for (const r of sc.p.routes || []) r._d = densify(r.pts);
  },
  camera(sc) { const g = geo(sc), K = sc.p.keys.map(k => { const [x, y] = g.P(k.lon, k.lat); return { t: k.t, x, y, z: k.z ?? 1 }; });
    // focus: the camera answers the word — it holds where it is until the place is named, then settles on it over ~1.1 s
    const F = (sc.p.places || []).filter(pl => pl.focus); if (F.length) { const base = new Camera(K.slice(), { drift: 0, seed: 5 });
      for (const pl of F) { const t0 = Math.max(0, (pl.t ?? 0) - .05), t1 = t0 + (pl.focusDur ?? 1.15), c0 = base.at(t0), [x, y] = g.P(pl.at[0] + (pl.fdx ?? 0), pl.at[1] + (pl.fdy ?? 0));
        for (let i = K.length - 1; i >= 0; i--) if (K[i].t > t0 - .05 && K[i].t < t1 + .4) K.splice(i, 1);
        K.push({ t: t0, x: c0.x, y: c0.y, z: c0.z }, { t: t1, x, y, z: pl.focus === true ? c0.z : pl.focus }); }
      K.sort((a, b) => a.t - b.t); }
    return new Camera(K, { drift: T.motion.drift * .12, seed: 5 }); },
  events(sc) { const p = sc.p, ev = [];
    for (const r of p.routes || []) if ((r.to ?? 1) > (r.from ?? 0)) ev.push({ t: r.t ?? 0, k: 'route', dur: r.dur ?? 3 });
    for (const h of p.highlight || []) ev.push({ t: h.t ?? 0, k: 'pen' });
    for (const pl of p.places || []) { if (pl.kind !== 'sea' && pl.kind !== 'note') ev.push({ t: pl.t ?? 0, k: 'place' }); if (pl.ring) ev.push({ t: (pl.t ?? 0) + .3, k: 'pen', dur: .55 }); }
    for (const r of p.rings || []) ev.push({ t: r.t, k: 'pen' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, g = geo(sc), M = META[sc.id], tex = TEX['atlas_' + sc.id], P = projector(g, cam, tiltAt(sc, u));
    fill(0, 0, W, H, T.color.black);
    // the sheet, strip by strip (far rows smaller); a soft lift shadow under its far edge reads as paper on the desk
    const dt = Math.max(1, 2 / P.k);
    for (let ty = 0; ty < g.TH; ty += dt) { const [x0, y0, s] = P.S(0, ty), [, y1] = P.S(0, ty + dt); if (y1 < -4 || y0 > H + 4 || s <= 0) continue;
      const tx0 = clamp(cam.x + ((W / 2 + (0 - W / 2) / s) - W / 2) / P.k - 4, 0, g.TW), tx1 = clamp(cam.x + ((W / 2 + (W - W / 2) / s) - W / 2) / P.k + 4, 0, g.TW); if (tx1 <= tx0) continue;
      X.drawImage(tex, tx0, ty, tx1 - tx0, Math.min(dt, g.TH - ty), x0 + tx0 * P.k * s, y0, (tx1 - tx0) * P.k * s, y1 - y0 + .7); }
    // light: a warm pool from the upper left, the far edge falling into the dark of the desk
    X.save(); X.globalCompositeOperation = 'multiply';
    const lg = X.createRadialGradient(W * .38, H * .40, H * .15, W * .5, H * .55, W * .78); lg.addColorStop(0, 'rgb(255,253,248)'); lg.addColorStop(.62, 'rgb(242,237,228)'); lg.addColorStop(1, 'rgb(178,170,158)');
    X.fillStyle = lg; X.fillRect(0, 0, W, H); X.restore();
    const fg = X.createLinearGradient(0, 0, 0, H * .34); fg.addColorStop(0, 'rgba(14,16,19,0.94)'); fg.addColorStop(.45, 'rgba(14,16,19,0.45)'); fg.addColorStop(1, 'rgba(14,16,19,0)'); X.fillStyle = fg; X.fillRect(0, 0, W, H * .34);
    const on = (q) => q[0] > -200 && q[0] < W + 200 && q[1] > -100 && q[1] < H + 100;

    // highlighted state / country: red wash, then the outline drawn on
    for (const h of p.highlight || []) { const rings = M.shapes[h.name]; if (!rings) continue; const t0 = h.t ?? 0, k = seg(u, t0, t0 + 1.4), a = ess(seg(u, t0 + .6, t0 + 1.4)) * (h.out ? 1 - ess(seg(u, h.out, h.out + .5)) : 1); if (k <= 0) continue;
      for (const r of rings) { const pts = r.map(q => P.LL(q[0], q[1]));
        X.save(); X.beginPath(); pts.forEach((q, i) => i ? X.lineTo(q[0], q[1]) : X.moveTo(q[0], q[1])); X.closePath(); X.fillStyle = rgba(RED(), .2 * a); X.fill(); X.restore();
        X.save(); X.strokeStyle = 'rgba(244,238,224,0.8)'; X.lineWidth = 7; X.lineJoin = 'round'; X.globalAlpha = (h.out ? 1 - ess(seg(u, h.out, h.out + .5)) : 1); poly(pts.concat([pts[0]]), eo(k)); X.stroke();
        X.strokeStyle = RED(); X.lineWidth = 3.2; poly(pts.concat([pts[0]]), eo(k)); X.stroke(); X.restore(); }
      const la = M.shape_at?.[h.name]; if (la && h.label !== false) { const q = P.LL(...(h.at || la)), ka = ess(seg(u, t0 + .9, t0 + 1.5)) * (h.out ? 1 - ess(seg(u, h.out, h.out + .5)) : 1);
        lab((h.label || h.name).toUpperCase(), q[0], q[1] + 12, { f: 'label', s: h.s ?? 34, w: 600, ls: 5, al: 'center', a: ka, c: '#8E1F25', hw: 8, id: sc.id + '.h.' + h.name }); } }

    // reference labels (chosen once at the widest framing)
    if (!sc._refs) sc._refs = chooseRefs(sc, g);
    const ra = ess(seg(u, p.refAt ?? .2, (p.refAt ?? .2) + .8));
    for (const l of sc._refs) { const st = REF[l.kind], s = st.caps ? l.name.toUpperCase() : l.name, la_ = l._at || l.at, q = P.LL(la_[0], la_[1]); if (!on(q)) continue;
      const fa = ra * clamp((q[1] - H * .16) / (H * .1)) * clamp(Math.min(q[0], W - q[0]) / 80);
      if (l.kind === 'city') { X.save(); X.globalAlpha = fa; X.beginPath(); X.arc(q[0], q[1], 4, 0, Math.PI * 2); X.fillStyle = '#3A342B'; X.fill(); X.lineWidth = 1.5; X.strokeStyle = HALO; X.stroke(); X.restore();
        lab(s, q[0] + 10, q[1] + 7, { ...st, a: fa, id: sc.id + '.r.' + l.name, pass: true }); }
      else if (l.kind === 'street') { const a2 = Math.atan2(l.dir[1], l.dir[0]); let ang = a2; if (ang > Math.PI / 2) ang -= Math.PI; if (ang < -Math.PI / 2) ang += Math.PI;
        const at = l._at || l.at, dir = l._dir || l.dir, q0 = P.LL(at[0], at[1]), q2 = P.LL(at[0] + dir[0] / g.cz * 50, at[1] - dir[1] * 50); q[0] = q0[0]; q[1] = q0[1]; const sa = Math.atan2(q2[1] - q[1], q2[0] - q[0]); let an = sa; if (an > Math.PI / 2) an -= Math.PI; if (an < -Math.PI / 2) an += Math.PI;
        rlab(s, q[0], q[1] + 6, an, { ...st, a: fa, id: sc.id + '.r.' + l.name, pass: true }); }
      else lab(s, q[0], q[1] + st.s * .3, { ...st, al: 'center', a: fa, id: sc.id + '.r.' + l.name, pass: true }); }

    // routes: red on a paper casing, drawn on; a moving marker at the tip
    for (const r of p.routes || []) { const k = routeK(r, u); if (k <= 0 && !(r.from > 0)) continue; const pts = r._d.map(q => P.LL(q[0], q[1]));
      X.save(); X.lineCap = 'round'; X.lineJoin = 'round'; if (r.style === 'dash') X.setLineDash([16, 11]);
      X.strokeStyle = 'rgba(244,238,224,0.85)'; X.lineWidth = (r.w ?? 4.2) + 4; poly(pts, k); X.stroke();
      X.strokeStyle = RED(); X.globalAlpha = r.a ?? 1; X.lineWidth = r.w ?? 4.2; poly(pts, k); X.stroke(); X.restore();
      if (r.ship) { const [lo, la] = along(r._d, k), q = P.LL(lo, la), sh = r.ship, ka = ess(seg(u, (r.t ?? 0) - .2, (r.t ?? 0) + .4)) * (sh.fade ? 1 - ess(seg(u, sh.fade, sh.fade + .5)) : 1);
        if (ka > 0 && on(q)) { X.save(); X.globalAlpha = ka; X.beginPath(); X.arc(q[0], q[1], 9, 0, Math.PI * 2); X.fillStyle = RED(); X.fill(); X.lineWidth = 3; X.strokeStyle = '#F4EEE0'; X.stroke(); X.restore();
          const side = sh.side ?? 1, nx = q[0] + side * 22, ny = q[1] - 14 + (sh.ldy ?? 0);
          lab(sh.name.toUpperCase(), nx, ny, { f: 'label', s: 26, w: 600, ls: 3, al: side > 0 ? 'left' : 'right', a: ka, c: INK, id: sc.id + '.' + r.id });
          if (sh.sub) lab(sh.sub.toUpperCase(), nx, ny + 25, { f: 'mono', s: 16, w: 500, ls: 1.5, al: side > 0 ? 'left' : 'right', a: ka, c: INK2, id: sc.id + '.' + r.id + 's' }); } } }

    // story places: red marker with a paper ring, ink name
    for (const pl of p.places || []) { const a = ess(seg(u, pl.t ?? 0, (pl.t ?? 0) + .5)) * (pl.out ? 1 - ess(seg(u, pl.out, pl.out + .4)) : 1); if (a <= 0) continue; const q = P.LL(pl.at[0], pl.at[1]); if (!on(q)) continue;
      if (pl.kind === 'sea') { lab(pl.name, q[0], q[1], { f: 'display', it: true, s: pl.s ?? 30, w: 400, ls: 4, al: 'center', c: '#45626F', a, halo: 'rgba(190,206,211,0.85)', pass: true }); continue; }
      const side = pl.side ?? 1, pop = eo(seg(u, pl.t ?? 0, (pl.t ?? 0) + .35));
      X.save(); X.globalAlpha = a; X.beginPath(); X.arc(q[0], q[1], (pl.kind === 'point' ? 6 : 8) * (.6 + .4 * pop), 0, Math.PI * 2); X.fillStyle = RED(); X.fill(); X.lineWidth = 3; X.strokeStyle = '#F4EEE0'; X.stroke();
      X.lineWidth = 1; X.strokeStyle = 'rgba(31,28,23,0.6)'; X.beginPath(); X.arc(q[0], q[1], (pl.kind === 'point' ? 6 : 8) * (.6 + .4 * pop) + 2, 0, Math.PI * 2); X.stroke(); X.restore();
      const lx = q[0] + side * 18, ly = q[1] + 10 + (pl.dy ?? 0);
      lab(pl.name.toUpperCase(), lx, ly, { f: 'label', s: pl.s ?? 30, w: 600, ls: 2, al: side > 0 ? 'left' : 'right', a, c: INK, hw: 7, id: sc.id + '.p.' + pl.name });
      if (pl.sub) lab(pl.sub.toUpperCase(), lx, ly + 24, { f: 'mono', s: 16, w: 500, ls: 1.5, al: side > 0 ? 'left' : 'right', a, c: INK2, id: sc.id + '.ps.' + pl.name });
      if (pl.ring) placeRing(u, pl, q, lx, ly, side); }

    // evidence rings around everything written at the spot
    for (const r of p.rings || []) { const k = seg(u, r.t, r.t + .6); if (k <= 0) continue; const q = P.LL(r.at[0], r.at[1]);
      const a = ess(seg(u, r.t + .3, r.t + .9)), side = r.side ?? 1, lx = q[0] + side * 42;
      const LO = { f: 'label', s: 28, w: 600, ls: 2.5 }, SO = { f: 'mono', s: 16, w: 500, ls: 1.5 };
      const lw = r.label ? tw(r.label.toUpperCase(), LO) : 0, sw = r.sub ? tw(r.sub.toUpperCase(), SO) : 0;
      let x0 = q[0] - 10, x1 = q[0] + 10, y0 = q[1] - 10, y1 = q[1] + 10;
      const grow = (a0, b0, a1, b1) => { x0 = Math.min(x0, a0); y0 = Math.min(y0, b0); x1 = Math.max(x1, a1); y1 = Math.max(y1, b1); };
      if (r.label) grow(side > 0 ? lx : lx - lw, q[1] - 6 - 28 * .82, side > 0 ? lx + lw : lx, q[1] - 6 + 28 * .24);
      if (r.sub) grow(side > 0 ? lx : lx - sw, q[1] + 22 - 16 * .82, side > 0 ? lx + sw : lx, q[1] + 22 + 16 * .24);
      for (const pl of p.places || []) { if (pl.kind === 'note' || pl.kind === 'sea' || u < (pl.t ?? 0)) continue; const pq = P.LL(pl.at[0], pl.at[1]); if (Math.hypot(pq[0] - q[0], pq[1] - q[1]) > 90) continue;
        const ps = pl.side ?? 1, sz = pl.s ?? 30, pw = tw(pl.name.toUpperCase(), { f: 'label', s: sz, w: 600, ls: 2 }), px = pq[0] + ps * 18, py = pq[1] + 10 + (pl.dy ?? 0);
        grow(Math.min(pq[0] - 10, ps > 0 ? px : px - pw), py - sz * .82, Math.max(pq[0] + 10, ps > 0 ? px + pw : px), py + sz * .24 + (pl.sub ? 24 : 0)); }
      X.save(); X.globalAlpha = .85; ringBox(x0, y0, x1, y1, k, { w: 7, pad: 14, c: 'rgba(244,238,224,0.75)' }); X.restore();
      ringBox(x0, y0, x1, y1, k, { w: 3.4, pad: 14 });
      if (r.label) { lab(r.label.toUpperCase(), lx, q[1] - 6, { ...LO, al: side > 0 ? 'left' : 'right', a, c: INK, hw: 7, id: sc.id + '.ring' });
        if (r.sub) lab(r.sub.toUpperCase(), lx, q[1] + 22, { ...SO, al: side > 0 ? 'left' : 'right', a, c: INK2, id: sc.id + '.rings' }); } }

    grain(0, 0, W, H, .035);
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .3, id: sc.id + '.slug' });
    legend(u, sc, g, P, M);
  },
};

// the ring round a named place: measured from the exact ink of the marker, the name and its sub-line (caps: no descenders), so it
// is snug and encloses every letter; a paper casing under the red keeps it crisp on any map colour. Drawn on 0.3 s after the word.
function placeRing(u, pl, q, lx, ly, side) {
  const r0 = (pl.ring.t ?? (pl.t ?? 0) + .3), k = seg(u, r0, r0 + T.motion.draw_ring), out = pl.out ? 1 - ess(seg(u, pl.out, pl.out + .4)) : 1; if (k <= 0 || out <= 0) return;
  const sz = pl.s ?? 30, nw = tw(pl.name.toUpperCase(), { f: 'label', s: sz, w: 600, ls: 2 }) - 2, mr = (pl.kind === 'point' ? 6 : 8) + 3;
  let x0 = q[0] - mr, x1 = q[0] + mr, y0 = q[1] - mr, y1 = q[1] + mr;
  const grow = (a0, b0, a1, b1) => { x0 = Math.min(x0, a0); y0 = Math.min(y0, b0); x1 = Math.max(x1, a1); y1 = Math.max(y1, b1); };
  grow(side > 0 ? lx : lx - nw, ly - sz * .73, side > 0 ? lx + nw : lx, ly + 1);
  if (pl.sub) { const sw = tw(pl.sub.toUpperCase(), { f: 'mono', s: 16, w: 500, ls: 1.5 }) - 1.5; grow(side > 0 ? lx : lx - sw, ly + 24 - 16 * .73, side > 0 ? lx + sw : lx, ly + 25); }
  const pad = pl.ring.pad ?? 12;
  X.save(); X.globalAlpha *= .8 * out; ringBox(x0, y0, x1, y1, k, { w: 8, pad, c: 'rgba(244,238,224,0.85)', flat: true }); X.restore();
  X.save(); X.globalAlpha *= out; ringBox(x0, y0, x1, y1, k, { w: 4, pad }); X.restore();
}

// top-right: a scale bar measured at the frame centre (miles, with km beneath) and the honesty note
function legend(u, sc, g, P, M) {
  const a = ess(seg(u, .5, 1.1)); if (a <= 0) return;
  const c = P.S(sc.camera.at(u).x, sc.camera.at(u).y);
  const pxPerKm = P.k * c[2] * g.ppd / 111.32;                    // north–south scale at the centre of the frame
  const nice = v => { const e = Math.pow(10, Math.floor(Math.log10(v))); for (const m of [1, 2, 5, 10]) if (m * e >= v) return m * e; return 10 * e; };
  let mi = nice(170 / (pxPerKm * 1.609344)), len = mi * 1.609344 * pxPerKm, ft = 0;
  if (mi < .5) { ft = nice(170 / (pxPerKm / 3280.84)); len = ft * pxPerKm / 3280.84; }
  const x1 = W - 96, x0 = x1 - len, y = 92, F = { f: 'mono', s: 16, w: 500, ls: 2 };
  const lbl = ft ? ft + ' FEET' : mi + (mi === 1 ? ' MILE' : ' MILES'), note = M.note || '';
  const w = Math.max(len, tw(lbl, F), note ? tw(note, F) : 0);
  X.save(); X.globalAlpha = a * .78; X.beginPath(); X.roundRect(x1 - w - 14, y - 30, w + 28, note ? 78 : 52, 3); X.fillStyle = T.color.black; X.fill(); X.restore();
  X.save(); X.globalAlpha = a; X.strokeStyle = T.color.paper; X.lineWidth = 2; X.beginPath(); X.moveTo(x0, y - 6); X.lineTo(x0, y); X.lineTo(x1, y); X.lineTo(x1, y - 6); X.moveTo((x0 + x1) / 2, y - 4); X.lineTo((x0 + x1) / 2, y); X.stroke(); X.restore();
  txt(lbl, x1, y - 12, { ...F, al: 'right', a, c: T.color.text, id: sc.id + '.scale' });
  if (note) txt(note, x1, y + 26, { ...F, al: 'right', a, c: T.color.text2, id: sc.id + '.note' });
}
