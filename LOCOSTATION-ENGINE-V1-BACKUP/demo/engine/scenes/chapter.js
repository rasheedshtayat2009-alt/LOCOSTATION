// LOCOSTATION · chapter / title card (used sparingly — the cold open is real footage, never a logo card)
// p: { kicker?, title, sub?, photo? (an optional dim background still), al?: 'left'|'center' }
import { X, W, H, T, seg, eo, plate } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';
import { titleBlock } from './common.js';

export default {
  camera(sc) { return preset(sc.cam || { move: 'hold' }, sc.dur); },
  draw(u, sc, cam) {
    const p = sc.p, al = p.al || 'left';
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0);
    if (p.photo) { camApply(cam, 1); plate(p.photo, 0, 0, W, H, { fx: p.fx, fy: p.fy }); reset();
      X.save(); X.fillStyle = 'rgba(10,14,17,.58)'; X.fillRect(0, 0, W, H); X.restore(); }
    X.restore();
    const x = al === 'center' ? W / 2 : T.layout.margin, y = H * .56;
    titleBlock(p.title, x, y, u, { kicker: p.kicker, sub: p.sub, al, at: .15, subW: W * .5 });
  },
};
