// LOCOSTATION · authentic document & engineering drawing presentation (scene family 7)
// A real scanned patent, drawing or specification sheet, presented as a plate in frame — never retyped, never redrawn,
// never passed off as something it isn't. The camera settles on the sheet, reads it with a slow push, and a leader can
// point out one labelled detail (a valve, a rivet, a wheel) without ringing or marking the page as if it were evidence.
// p: { doc: id, caption?, place?, date?, rot?, push? }
import { X, W, H, T, IMG, seg, eo, placeCard, printObj } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';
import { statement } from './common.js';

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: sc.p.push ?? 1.12 }, sc.dur); },
  draw(u, sc, cam) {
    const p = sc.p;
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0); camApply(cam, 1);
    // sized to the sheet's own aspect so the whole page fits inside a top/bottom margin — never so tall that the
    // page itself runs into the caption zone (a bright scan behind light caption text is unreadable).
    const im = IMG[p.doc], ar = im ? im.width / im.height : .7, topM = H * .09, botM = H * .14;
    const availH = H - topM - botM, w = Math.min(W * .62, availH * ar), h = w / ar;
    const x = (W - w) / 2, y = topM + (availH - h) / 2;
    printObj(p.doc, x, y, w, { rot: p.rot ?? -.006 });
    reset(); X.restore();
    if (p.place && u > .25) placeCard(p.place, p.date, 56, 56, { a: eo(seg(u, .25, .55)) });
    if (p.caption) statement([p.caption], T.layout.margin, H - T.layout.margin - 6, u, { at: p.captionAt ?? .5, s: T.type.sizes.body, w: 500, c: T.color.text2 });
  },
};
