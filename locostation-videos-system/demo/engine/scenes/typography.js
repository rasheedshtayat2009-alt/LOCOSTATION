// Cinematic typography: a few lines set large in the display serif, each rising out of its own mask on a slow push.
// For moments that need words and nothing else (a date of death, a closing sentence). Never a slide: one idea, generous space,
// timed to the voice. p: {lines:[{text, at, s, f, it, c:'text'|'text2'|'red', ls, caps}], x, y, lh, al, rule:{at, w}, bg:'black'|{id, crop, a}}
import { X, W, H, T, IMG, clamp, seg, lerp, eo, eoq, ess, rgba, fill, line, txt, tw, img, grain } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, rawCrop } from './common.js';

const C = c => c === 'text2' ? T.color.text2 : c === 'red' ? '#D9575C' : c === 'faint' ? T.color.faint : T.color.text;

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.04 }, sc.dur); },
  events(sc) { return []; },
  draw(u, sc, cam) {
    const p = sc.p, al = p.al || 'center', x0 = p.x ?? (al === 'center' ? W / 2 : 160);
    fill(0, 0, W, H, T.color.black);
    if (p.bg && p.bg.id && IMG[p.bg.id]) { apply(cam, .6); const c = rawCrop(p.bg.id, p.bg.crop), k = Math.max(W / c.sw, H / c.sh) * 1.06; X.save(); X.globalAlpha = (p.bg.a ?? .14) * ess(seg(u, 0, 1.2)); img(p.bg.id, c.sx, c.sy, c.sw, c.sh, (W - c.sw * k) / 2, (H - c.sh * k) / 2, c.sw * k, c.sh * k, { decor: true }); X.restore(); }
    apply(cam, 1);
    const lh = p.lh ?? 84, total = p.lines.reduce((a, L) => a + (L.lh ?? lh), 0); let y = p.y ?? (H / 2 - total / 2 + lh * .7);
    for (const [i, L] of p.lines.entries()) { const k = eoq(seg(u, L.at, L.at + .9)), s = L.s ?? 64, f = L.f || 'display', text = L.caps ? L.text.toUpperCase() : L.text;
      if (k > 0) { X.save(); X.beginPath(); X.rect(0, y - s * 1.05, W, s * 1.35); X.clip();
        txt(text, x0, y + (1 - k) * s * .9, { f, s, w: L.w ?? (f === 'display' ? 500 : 500), it: L.it, ls: L.ls ?? (f === 'display' ? 0 : 4), al, c: C(L.c), id: sc.id + '.' + i }); X.restore(); }
      y += L.lh ?? lh; }
    if (p.rule) { const k = eo(seg(u, p.rule.at, p.rule.at + .8)), w = (p.rule.w ?? 240) * k, ry = p.rule.y ?? y - lh * .35; line(al === 'center' ? x0 - w / 2 : x0, ry, al === 'center' ? x0 + w / 2 : x0 + w, ry, p.rule.red ? T.color.red : rgba(T.color.paper, .55), 1.5); }
    reset(); grain(0, 0, W, H, .06);
  },
};
