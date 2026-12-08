// LOCOSTATION · authentic historical photograph (scene family 3) and photographic parallax (family 5)
// A real photograph, full bleed, with restrained camera movement only: a slow push or a two/three-layer parallax cut
// along the photograph's own edges when the composition earns it (a platform crowd behind a locomotive, say). Never
// surrounded by a decorative frame; never covered with graphics. A caption/place card is optional and brief.
// p: { photo: id, fx?, fy?, z0?, z1?, layers?: [{id, depth, fx?, fy?}], place?, date?, caption?,
//      box?: true | { wFrac?, topM?, botM? } — for a source too low-res to cover the full frame within the QC
//      upscale budget: sized to the photo's own resolution and set as a plate in frame instead, never blown up
//      past what the real pixels support (see tokens.json qc.max_upscale.photo) }
import { X, W, H, T, IMG, seg, eo, placeCard, plate } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';
import { statement } from './common.js';

export default {
  camera(sc) {
    if (sc.p.layers) return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.06 }, sc.dur);
    if (sc.p.box) return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.05 }, sc.dur);
    return preset(sc.cam || { move: 'push', focus: [W * (sc.p.fx ?? .5), H * (sc.p.fy ?? .5)], z0: sc.p.z0 ?? 1.0, z1: sc.p.z1 ?? 1.1 }, sc.dur);
  },
  draw(u, sc, cam) {
    const p = sc.p;
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0);
    if (p.layers) {
      // a photograph cut into depth layers along its own edges — real pixels only, no invented geometry
      for (const L of p.layers) { camApply(cam, L.depth ?? 1); plate(L.id, 0, 0, W, H, { fx: L.fx ?? p.fx, fy: L.fy ?? p.fy, grain: 0 }); }
      reset();
    } else if (p.box) {
      const b = p.box === true ? {} : p.box, im = IMG[p.photo], ar = im ? im.width / im.height : 4 / 3;
      const budget = T.qc.max_upscale.photo, zCeil = (sc.cam && sc.cam.z1) ?? 1.05;
      const maxW = im ? budget * im.width / zCeil : W * (b.wFrac ?? .6);
      const topM = H * (b.topM ?? .14), botM = H * (b.botM ?? .14), availH = H - topM - botM;
      const w = Math.min(maxW, availH * ar, W * (b.wFrac ?? .66)), h = w / ar;
      const x = (W - w) / 2, y = topM + (availH - h) / 2;
      camApply(cam, 1); plate(p.photo, x, y, w, h, { fx: p.fx, fy: p.fy, shadow: true, elev: .08, border: true, borderC: 'rgba(237,231,220,.15)' }); reset();
    } else {
      camApply(cam, 1); plate(p.photo, 0, 0, W, H, { fx: p.fx, fy: p.fy }); reset();
    }
    X.restore();
    if (p.place && u > (p.placeAt ?? .35)) placeCard(p.place, p.date, 56, 56, { a: eo(seg(u, p.placeAt ?? .35, (p.placeAt ?? .35) + .3)) });
    if (p.caption) statement([p.caption], T.layout.margin, H - T.layout.margin - 10, u, { at: p.captionAt ?? .6, s: T.type.sizes.body + 2, w: 500, shadow: 12 });
  },
};
