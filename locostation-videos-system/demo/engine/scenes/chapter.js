// Chapter transition: a short held card that tells the viewer where the story has moved. Numeral in the display serif,
// a hairline drawn out from the centre, the title in spaced condensed capitals, an optional dateline. The ground is black with
// engraved water-lines (vintage engraving borrow) or the faint ghost of an asset; nothing flashes.
// p: {num:'II', title, sub, bg:'lines'|'plain'|{id, crop, a}, at}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, eoq, ess, rgba, fill, line, txt, tw, img, grain, hash } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, rawCrop } from './common.js';

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.035 }, sc.dur); },
  events(sc) { return [{ t: (sc.p.at ?? .15) + .2, k: 'chapter' }]; },
  draw(u, sc, cam) {
    const p = sc.p, a = p.at ?? .15;
    fill(0, 0, W, H, T.color.black);
    apply(cam, .6);
    if ((p.bg || 'lines') === 'lines') { X.save(); X.strokeStyle = rgba(T.color.paper, .06); X.lineWidth = 1;
      for (let i = 0; i < 46; i++) { const y = 80 + i * 22; X.beginPath(); for (let x = -100; x <= W + 100; x += 24) { const yy = y + Math.sin(x * .006 + i * .7 + u * .35) * 5 + Math.sin(x * .017 + i) * 1.5; x === -100 ? X.moveTo(x, yy) : X.lineTo(x, yy); } X.stroke(); } X.restore(); }
    else if (p.bg && p.bg.id && IMG[p.bg.id]) { const c = rawCrop(p.bg.id, p.bg.crop), k = Math.max(W / c.sw, H / c.sh) * 1.05; X.save(); X.globalAlpha = p.bg.a ?? .12; img(p.bg.id, c.sx, c.sy, c.sw, c.sh, (W - c.sw * k) / 2, (H - c.sh * k) / 2, c.sw * k, c.sh * k, { decor: true }); X.restore(); }
    apply(cam, 1);
    const k1 = eoq(seg(u, a, a + .7)), k2 = eo(seg(u, a + .25, a + .9)), k3 = ess(seg(u, a + .35, a + .95)), cy = H / 2 + 10;
    if (u >= a) { X.save(); X.beginPath(); X.rect(0, cy - 190, W, 150); X.clip();
    txt(p.num, W / 2, cy - 64 + (1 - k1) * 60, { f: 'display', s: 112, w: 400, al: 'center', c: T.color.text, id: sc.id + '.num' }); X.restore(); }
    const hw = 220 * k2; line(W / 2 - hw, cy - 14, W / 2 + hw, cy - 14, rgba(T.color.paper, .6), 1.5);
    txt(p.title.toUpperCase(), W / 2, cy + 46, { f: 'label', s: 36, w: 500, ls: 9, al: 'center', c: T.color.text, a: k3, id: sc.id + '.title' });
    if (p.sub) txt(p.sub.toUpperCase(), W / 2, cy + 92, { f: 'mono', s: 18, w: 400, ls: 3, al: 'center', c: T.color.text2, a: ess(seg(u, a + .55, a + 1.1)), id: sc.id + '.sub' });
    reset(); grain(0, 0, W, H, .06);
  },
};
