// Layered photographic parallax (2.5D). One authentic photograph, split by polygons drawn in its own pixels into planes;
// every plane is the same picture drawn through the shared camera at its own depth, so the near planes travel further than the far ones.
// The cut edges get a soft contact shadow, and moves stay small (the planes are never pulled far enough apart to open holes).
// p: {photo, crop, overscan:1.12, layers:[{poly:[[x,y],...] raw px, depth}], base:.7, light:{at, dur} (one soft sweep), slug, caption, tagAt, tint}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, ess, rgba, fill, img, grain, vignette } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, srcTag, rawCrop, rawPt, slug, statement, M } from './common.js';

function frame(sc) { // the picture placed to cover the frame (world = screen at z=1), with overscan so planes never show an edge
  const p = sc.p, c = rawCrop(p.photo, p.crop), os = p.overscan ?? 1.12, k = Math.max(W / c.sw, H / c.sh) * os;
  const w = c.sw * k, h = c.sh * k, x = (W - w) / 2 + (p.ox ?? 0), y = (H - h) / 2 + (p.oy ?? 0);
  return { ...c, k, x, y, w, h, map: (ax, ay) => [x + (ax - c.sx) * k, y + (ay - c.sy) * k] };
}

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.07 }, sc.dur); },
  events(sc) { return sc.p.slug ? [{ t: sc.p.slugAt ?? .4, k: 'type', dur: .8 }] : []; },
  draw(u, sc, cam) {
    const p = sc.p, f = frame(sc);
    apply(cam, p.base ?? .7);
    img(p.photo, f.sx, f.sy, f.sw, f.sh, f.x, f.y, f.w, f.h, { tagged: true });
    for (const L of p.layers || []) {
      const pts = L.poly.map(q => { const a = rawPt(p.photo, q); return f.map(a[0], a[1]); });
      apply(cam, L.depth ?? 1);
      // contact shadow under the near plane's edge (light from the upper left)
      X.save(); X.shadowColor = 'rgba(0,0,0,0.55)'; X.shadowBlur = 36; X.shadowOffsetX = 10; X.shadowOffsetY = 14; X.beginPath(); pts.forEach((q, i) => i ? X.lineTo(q[0], q[1]) : X.moveTo(q[0], q[1])); X.closePath();
      X.fillStyle = 'rgba(0,0,0,0.35)'; X.fill(); X.restore();
      X.save(); X.beginPath(); pts.forEach((q, i) => i ? X.lineTo(q[0], q[1]) : X.moveTo(q[0], q[1])); X.closePath(); X.clip();
      img(p.photo, f.sx, f.sy, f.sw, f.sh, f.x, f.y, f.w, f.h, { tagged: true }); X.restore();
    }
    reset(); grain(0, 0, W, H, T.grain.photo * .8);
    // one soft sweep of light across the picture (motivated by nothing louder than a cloud): optional
    if (p.light) { const k = seg(u, p.light.at ?? 0, (p.light.at ?? 0) + (p.light.dur ?? 4)); if (k > 0 && k < 1) { const x = lerp(-W * .4, W * 1.4, ess(k));
      const g = X.createLinearGradient(x - 500, 0, x + 500, H * .3); g.addColorStop(0, 'rgba(236,229,213,0)'); g.addColorStop(.5, 'rgba(236,229,213,0.06)'); g.addColorStop(1, 'rgba(236,229,213,0)');
      X.save(); X.globalCompositeOperation = 'screen'; X.fillStyle = g; X.fillRect(0, 0, W, H); X.restore(); } }
    // lower band for type over a photograph: a gradient, never a box
    if (p.caption || p.tagAt != null) { const g = X.createLinearGradient(0, H * .62, 0, H); g.addColorStop(0, 'rgba(14,16,19,0)'); g.addColorStop(1, 'rgba(14,16,19,0.82)'); X.fillStyle = g; X.fillRect(0, H * .62, W, H * .38); }
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .4, id: sc.id + '.slug' });
    if (p.caption) statement(p.caption.lines, M(), H - M() - 34 - (p.caption.lines.length - 1) * 50, u, { at: p.caption.at ?? 1, s: p.caption.s || 40, id: sc.id + '.cap', shadow: 16 });
    srcTag(p.photo, M(), H - M() + 30, u, { at: p.tagAt ?? .8, id: sc.id + '.tag' });
  },
};
