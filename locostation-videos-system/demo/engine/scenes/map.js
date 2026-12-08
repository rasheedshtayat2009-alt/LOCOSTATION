// 3D-feeling map explainer (2.5D): coastlines from Natural Earth rendered once into an engraved texture (charcoal land, black sea,
// paper water-lining around every coast — the vintage engraving borrow), then laid on a tilted plane under the shared camera.
// Routes, ships, signals and labels are projected into screen space each frame, so type stays upright and sharp. No borders.
// p: {view:[lon0,lon1,lat0,lat1], span (deg of longitude across the frame at z=1), tilt:[a0,a1] (deg), keys:[{t, lon, lat, z}],
//     places:[{name, at:[lon,lat], t, kind:'city'|'sea'|'point', side, dy}], routes:[{id, pts:[[lon,lat]...], style:'dash'|'solid', from, to, t, dur,
//     ship:{name, photo, w, dx, dy, side}}], signals:[{route, k | at:[lon,lat], t, label, sub}], rings:[{at:[lon,lat], t, label, sub, side}], slug, tag}
import { X, W, H, T, DATA, clamp, seg, lerp, eo, eio, ess, eoq, rgba, fill, line, txt, tw, ring, ringBox, poly, grain, loadJSON, rnd } from '../core.js';
import { Camera } from '../camera.js';
import { print, srcTag, slug, M } from './common.js';
import ATLAS from './atlas.js';   // p.look === 'atlas': the real-map look (engine/scenes/atlas.js); the engraved look below stays for older films

const TEX = {};
function geo(sc) {
  const p = sc.p, [lo0, lo1, la0, la1] = p.view, cz = Math.cos((la0 + la1) / 2 * Math.PI / 180), ppd = p.ppd ?? 72;
  const TW = Math.round((lo1 - lo0) * cz * ppd), TH = Math.round((la1 - la0) * ppd);
  return { lo0, lo1, la0, la1, cz, ppd, TW, TH, k0: W / ((p.span ?? (lo1 - lo0)) * cz * ppd), P: (lo, la) => [(lo - lo0) * cz * ppd, (la1 - la) * ppd] };
}
// the engraved texture is baked offline by tools/mapbake.py (same projection); the page only loads it
export const texKey = (view, ppd) => 'map_' + view.map(v => String(v).replace('-', 'm').replace('.', 'p')).join('_') + '_' + ppd;
function texture(sc, g) { return TEX[texKey(sc.p.view, g.ppd)]; }

// camera (texture px) + tilt → screen
function projector(g, cam, tilt) {
  const k = g.k0 * cam.z, th = tilt * Math.PI / 180, sn = Math.sin(th), cs = Math.cos(th), py = H * .56, FL = 2300;
  const S = (tx, ty) => { const fx = (tx - cam.x) * k + W / 2, fy = (ty - cam.y) * k + H / 2, dy = fy - py, s = FL / (FL - dy * sn); return [W / 2 + (fx - W / 2) * s, py + dy * cs * s, s]; };
  return { k, sn, cs, py, FL, S, LL: (lo, la) => { const [a, b] = g.P(lo, la); return S(a, b); } };
}
function densify(pts, n = 24) { const o = []; for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < n; j++) o.push([lerp(pts[i][0], pts[i + 1][0], j / n), lerp(pts[i][1], pts[i + 1][1], j / n)]); o.push(pts[pts.length - 1]); return o; }
function along(pts, k) { let L = 0; const d = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); d.push(l); L += l; }
  let r = L * clamp(k); for (let i = 1; i < pts.length; i++) { if (r <= d[i - 1]) { const f = r / d[i - 1]; return [lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f), i]; } r -= d[i - 1]; } const q = pts[pts.length - 1]; return [q[0], q[1], pts.length - 1]; }
const routeK = (r, u) => lerp(r.from ?? 0, r.to ?? 1, ess(seg(u, r.t ?? 0, (r.t ?? 0) + (r.dur ?? 3))));

const ENGRAVED = {
  async load(sc) { const k = texKey(sc.p.view, sc.p.ppd ?? 72);
    if (!TEX[k]) TEX[k] = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('map texture missing: assets/' + k + '.png (run tools/mapbake.py)')); i.src = 'assets/' + k + '.png'; });
    for (const r of sc.p.routes || []) r._d = densify(r.pts); },
  camera(sc) { const g = geo(sc); return new Camera(sc.p.keys.map(k => { const [x, y] = g.P(k.lon, k.lat); return { t: k.t, x, y, z: k.z ?? 1 }; }), { drift: T.motion.drift * .3, seed: 5 }); },
  events(sc) { const p = sc.p, ev = [];
    for (const r of p.routes || []) if ((r.to ?? 1) > (r.from ?? 0)) ev.push({ t: r.t ?? 0, k: 'route', dur: r.dur ?? 3 });
    for (const s of p.signals || []) ev.push({ t: s.t, k: 'signal', dur: 2.2 });
    for (const r of p.rings || []) ev.push({ t: r.t, k: 'pen' }); return ev; },
  draw(u, sc, cam) {
    const p = sc.p, g = geo(sc), tex = texture(sc, g), tl = p.tilt || [34, 38], tilt = lerp(tl[0], tl[1] ?? tl[0], ess(clamp(u / sc.dur)));
    const P = projector(g, cam, tilt);
    fill(0, 0, W, H, '#08090B');
    // the plane, strip by strip (far rows smaller)
    const dt = Math.max(1, 3 / P.k);
    for (let ty = 0; ty < g.TH; ty += dt) { const [x0, y0, s] = P.S(0, ty), [, y1] = P.S(0, ty + dt); if (y1 < -4 || y0 > H + 4 || s <= 0) continue;
      // only the columns this strip shows on screen
      const tx0 = clamp(cam.x + ((W / 2 + (0 - W / 2) / s) - W / 2) / P.k - 4, 0, g.TW), tx1 = clamp(cam.x + ((W / 2 + (W - W / 2) / s) - W / 2) / P.k + 4, 0, g.TW); if (tx1 <= tx0) continue;
      X.drawImage(tex, tx0, ty, tx1 - tx0, Math.min(dt, g.TH - ty), x0 + tx0 * P.k * s, y0, (tx1 - tx0) * P.k * s, y1 - y0 + .7); }
    // horizon fog + depth haze
    const fg = X.createLinearGradient(0, 0, 0, H * .5); fg.addColorStop(0, 'rgba(8,9,11,0.96)'); fg.addColorStop(.55, 'rgba(8,9,11,0.35)'); fg.addColorStop(1, 'rgba(8,9,11,0)'); X.fillStyle = fg; X.fillRect(0, 0, W, H * .5);
    grain(0, 0, W, H, .05);
    const on = (q) => q[0] > -200 && q[0] < W + 200 && q[1] > -100 && q[1] < H + 100;
    // routes
    for (const r of p.routes || []) { const k = routeK(r, u); if (k <= 0 && !(r.from > 0)) continue; const pts = r._d.map(q => P.LL(q[0], q[1]));
      X.save(); X.strokeStyle = r.c === 'red' ? T.color.red : T.color.paper; X.globalAlpha = r.a ?? .9; X.lineWidth = r.w ?? 2.6; X.lineCap = 'round'; if (r.style === 'dash') X.setLineDash([12, 10]);
      X.shadowColor = 'rgba(0,0,0,0.8)'; X.shadowBlur = 6; poly(pts, k); X.stroke(); X.restore();
      if (r.ship) { const [lo, la] = along(r._d, k), q = P.LL(lo, la), sh = r.ship, ka = ess(seg(u, (r.t ?? 0) - .2, (r.t ?? 0) + .4)) * (sh.fade ? 1 - ess(seg(u, sh.fade, sh.fade + .5)) : 1);
        if (ka > 0 && on(q)) { X.save(); X.globalAlpha = ka; X.beginPath(); X.arc(q[0], q[1], 8, 0, Math.PI * 2); X.fillStyle = T.color.paper; X.fill(); X.lineWidth = 2; X.strokeStyle = T.color.black; X.stroke(); X.restore();
          const side = sh.side ?? 1, nx = q[0] + side * 22, ny = q[1] - 14 + (sh.ldy ?? 0), la = ka * ess(seg(u, sh.labelAt ?? -1, (sh.labelAt ?? -1) + .5)) * (sh.labelOut != null ? 1 - ess(seg(u, sh.labelOut, sh.labelOut + .4)) : 1);
          txt(sh.name.toUpperCase(), nx, ny, { edge: true, f: 'label', s: 24, w: 600, ls: 3, al: side > 0 ? 'left' : 'right', a: la, c: T.color.text, shadow: 10, id: sc.id + '.' + r.id });
          if (sh.sub) txt(sh.sub.toUpperCase(), nx, ny + 24, { edge: true, f: 'mono', s: 15, w: 400, ls: 1.5, al: side > 0 ? 'left' : 'right', a: la, c: T.color.text2, shadow: 10, id: sc.id + '.' + r.id + 's' });
          if (sh.photo) { const pw = sh.w ?? 230, kk = eo(seg(u, sh.photoAt ?? (r.t ?? 0), (sh.photoAt ?? (r.t ?? 0)) + .7)) * ka * (sh.photoOut != null ? 1 - ess(seg(u, sh.photoOut, sh.photoOut + .4)) : 1); if (kk > 0) { const cx = q[0] + (sh.dx ?? side * 170), cy = q[1] + (sh.dy ?? -170);
            X.save(); X.globalAlpha = kk * .7; X.strokeStyle = T.color.paper; X.lineWidth = 1; X.beginPath(); X.moveTo(q[0], q[1] - 10); X.lineTo(cx, cy + 40); X.stroke(); X.restore();
            const pr = print(sh.photo, cx, cy + (1 - kk) * 20, pw, { rot: sh.rot ?? -.02, a: kk, elev: .2 }); } } } } }
    // places
    for (const pl of p.places || []) { const a = ess(seg(u, pl.t ?? 0, (pl.t ?? 0) + .5)) * (pl.out ? 1 - ess(seg(u, pl.out, pl.out + .4)) : 1); if (a <= 0) continue; const q = P.LL(pl.at[0], pl.at[1]); if (!on(q)) continue;
      if (pl.kind === 'note') { txt(pl.name.toUpperCase(), q[0], q[1], { edge: true, f: 'mono', s: pl.s ?? 17, w: 500, ls: 2.5, al: pl.al || 'center', c: T.color.text2, a, shadow: 10, id: sc.id + '.n.' + pl.name }); continue; }
      if (pl.kind === 'sea') { txt(pl.name.toUpperCase(), q[0], q[1], { edge: true, f: 'display', it: true, s: pl.s ?? 30, w: 400, ls: 9, al: 'center', c: rgba(T.color.paper, .55), a, pass: true }); continue; }
      const side = pl.side ?? 1; X.save(); X.globalAlpha = a; X.beginPath(); X.arc(q[0], q[1], pl.kind === 'point' ? 5 : 6, 0, Math.PI * 2); X.fillStyle = T.color.black; X.fill(); X.strokeStyle = T.color.paper; X.lineWidth = 2; X.stroke(); X.restore();
      txt(pl.name.toUpperCase(), q[0] + side * 16, q[1] + 8 + (pl.dy ?? 0), { edge: true, f: 'label', s: pl.s ?? 22, w: 500, ls: 3, al: side > 0 ? 'left' : 'right', a, c: T.color.text, shadow: 10, id: sc.id + '.p.' + pl.name }); }
    // signals (wireless): red rings travelling outward from a point on a route, flattened by the tilt
    for (const s of p.signals || []) { if (u < s.t) continue; const r = (p.routes || []).find(r => r.id === s.route); const ll = s.at || (r ? along(r._d, s.k ?? routeK(r, u)) : null); if (!ll) continue; const q = P.LL(ll[0], ll[1]);
      for (let i = 0; i < (s.n ?? 4); i++) { const kk = (u - s.t - i * .32) / 2.0; if (kk <= 0 || kk >= 1) continue; const R = 30 + kk * (s.r ?? 420) * q[2];
        X.save(); X.globalAlpha = (1 - kk) * .9; X.strokeStyle = T.color.red; X.lineWidth = 2.5; X.beginPath(); X.ellipse(q[0], q[1], R, R * P.cs, 0, 0, Math.PI * 2); X.stroke(); X.restore(); }
      const a = ess(seg(u, s.t + .3, s.t + .9)); if (s.label) { txt(s.label.toUpperCase(), q[0] + (s.dx ?? -30), q[1] + (s.dy ?? 70), { edge: true, f: 'label', s: 24, w: 600, ls: 3, al: (s.dx ?? -30) < 0 ? 'right' : 'left', a, c: '#E0676C', shadow: 12, id: sc.id + '.sig' });
        if (s.sub) txt(s.sub.toUpperCase(), q[0] + (s.dx ?? -30), q[1] + (s.dy ?? 70) + 26, { edge: true, f: 'mono', s: 15, ls: 1.5, al: (s.dx ?? -30) < 0 ? 'right' : 'left', a, c: T.color.text2, shadow: 10, id: sc.id + '.sigs' }); } }
    // evidence rings: the red ring encloses everything written at that spot (the place name beside it, the ring's own label and sub), never just the dot
    for (const r of p.rings || []) { const k = seg(u, r.t, r.t + .6); if (k <= 0) continue; const q = P.LL(r.at[0], r.at[1]);
      const a = ess(seg(u, r.t + .3, r.t + .9)), side = r.side ?? 1, lx = q[0] + side * 42;
      const LO = { f: 'label', s: 26, w: 600, ls: 3 }, SO = { f: 'mono', s: 16, ls: 1.5 };
      const lw = r.label ? tw(r.label.toUpperCase(), LO) : 0, sw = r.sub ? tw(r.sub.toUpperCase(), SO) : 0;
      let x0 = q[0] - 10, x1 = q[0] + 10, y0 = q[1] - 10, y1 = q[1] + 10;
      const grow = (a0, b0, a1, b1) => { x0 = Math.min(x0, a0); y0 = Math.min(y0, b0); x1 = Math.max(x1, a1); y1 = Math.max(y1, b1); };
      if (r.label) grow(side > 0 ? lx : lx - lw, q[1] - 6 - 26 * .82, side > 0 ? lx + lw : lx, q[1] - 6 + 26 * .24);
      if (r.sub) grow(side > 0 ? lx : lx - sw, q[1] + 22 - 16 * .82, side > 0 ? lx + sw : lx, q[1] + 22 + 16 * .24);
      for (const pl of p.places || []) { if (pl.kind === 'note' || pl.kind === 'sea' || u < (pl.t ?? 0)) continue; const pq = P.LL(pl.at[0], pl.at[1]); if (Math.hypot(pq[0] - q[0], pq[1] - q[1]) > 90) continue;
        const ps = pl.side ?? 1, pw = tw(pl.name.toUpperCase(), { f: 'label', s: pl.s ?? 22, w: 500, ls: 3 }), px = pq[0] + ps * 16, py = pq[1] + 8 + (pl.dy ?? 0), sz = pl.s ?? 22;
        grow(Math.min(pq[0] - 8, ps > 0 ? px : px - pw), py - sz * .82, Math.max(pq[0] + 8, ps > 0 ? px + pw : px), py + sz * .24); }
      ringBox(x0, y0, x1, y1, k, { w: 3, pad: 14 });
      if (r.label) { txt(r.label.toUpperCase(), lx, q[1] - 6, { edge: true, ...LO, al: side > 0 ? 'left' : 'right', a, c: T.color.text, shadow: 12, id: sc.id + '.ring' });
        if (r.sub) txt(r.sub.toUpperCase(), lx, q[1] + 22, { edge: true, ...SO, al: side > 0 ? 'left' : 'right', a, c: T.color.text2, shadow: 10, id: sc.id + '.rings' }); } }
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .3, id: sc.id + '.slug' });
    srcTag(null, M(), H - M() + 30, u, { at: .6, text: p.tag || 'Map · Natural Earth · routes approximate', status: 'reconstruction', id: sc.id + '.tag' });
  },
};
const pick = sc => sc.p.look === 'atlas' ? ATLAS : ENGRAVED;
export default {
  load: sc => pick(sc).load(sc), camera: sc => pick(sc).camera(sc), events: sc => pick(sc).events(sc), draw: (u, sc, cam) => pick(sc).draw(u, sc, cam),
};
