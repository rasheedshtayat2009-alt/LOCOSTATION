// Constructivist montage (kino borrow, used once, at the turning point): everything on a single −18° axis —
// tilted picture panels cut in on the beat, a red band, heavy condensed capitals, a Morse rhythm running along the axis.
// p: {axis:-18, panels:[{id, crop, x, y, w, h, at, fx, fy, z}], words:[{text, at, x, y, s, c:'paper'|'red'|'black', al}],
//     band:{at, y, h}, morse:{text, at, y, cps}, slug}
import { X, W, H, T, clamp, seg, lerp, eo, eio, ess, eoq, rgba, fill, txt, tw, cover, grain, liftShadow, qcPanel } from '../core.js';
import { preset } from '../camera.js';
import { apply, reset, srcTag, rawCrop, slug, M } from './common.js';

const MORSE = { A: '.-', B: '-...', C: '-.-.', D: '-..', E: '.', F: '..-.', G: '--.', H: '....', I: '..', J: '.---', K: '-.-', L: '.-..', M: '--', N: '-.', O: '---', P: '.--.', Q: '--.-', R: '.-.', S: '...', T: '-', U: '..-', V: '...-', W: '.--', X: '-..-', Y: '-.--', Z: '--..', 1: '.----', 2: '..---', 3: '...--', 4: '....-', 5: '.....', 6: '-....', 7: '--...', 8: '---..', 9: '----.', 0: '-----' };
export const morseUnits = s => { const o = []; for (const w of s.toUpperCase().split(' ')) { for (const ch of w) { for (const m of MORSE[ch] || '') o.push(m === '.' ? 1 : 3, -1); o.push(-2); } o.push(-4); } return o; };
const colour = c => c === 'red' ? T.color.red : c === 'black' ? T.color.black : T.color.paper;

export default {
  camera(sc) { return preset(sc.cam || { move: 'push', z0: 1.0, z1: 1.05 }, sc.dur); },
  events(sc) { const p = sc.p, ev = (p.panels || []).map(q => ({ t: q.at, k: 'cut' }));
    if (p.band) ev.push({ t: p.band.at, k: 'band' });
    if (p.morse) { let t = p.morse.at; const unit = 1 / (p.morse.cps ?? 14); for (const v of morseUnits(p.morse.text)) { if (v > 0) ev.push({ t, k: 'morse', dur: v * unit * .9 }); t += Math.abs(v) * unit; } }
    return ev; },
  draw(u, sc, cam) {
    const p = sc.p, ang = (p.axis ?? -18) * Math.PI / 180;
    fill(0, 0, W, H, T.color.black);
    apply(cam, .7);
    X.save(); X.translate(W / 2, H / 2); X.rotate(ang); X.translate(-W / 2, -H / 2);
    // the red band (enters along the axis)
    if (p.band) { const k = eoq(seg(u, p.band.at, p.band.at + .45)); const by = p.band.y ?? H * .5, bh = p.band.h ?? 170; fill(-W * .5, by - bh / 2, (W * 2) * k, bh, T.color.red); }
    // panels cut in (no fades: montage cuts), each a slow drift inside its frame
    apply(cam, 1); X.translate(W / 2, H / 2); X.rotate(ang); X.translate(-W / 2, -H / 2);
    for (const q of p.panels || []) { if (u < q.at) continue; const d = (u - q.at), c = rawCrop(q.id, q.crop);
      liftShadow(q.x, q.y, q.w, q.h, .12, 1);
      X.save(); X.beginPath(); X.rect(q.x, q.y, q.w, q.h); X.clip(); cover(q.id, q.x, q.y, q.w, q.h, { fx: q.fx, fy: q.fy, z: (q.z ?? 1.1) + d * .012, tagged: true }); X.restore();
      grain(q.x, q.y, q.w, q.h, T.grain.photo); qcPanel(sc.id + '.' + q.id, q.x, q.y, q.w, q.h, { layer: 'image' }); }
    // Morse rhythm along the axis
    if (p.morse) { const m = p.morse, unit = 1 / (m.cps ?? 14), gx = 18; let t = m.at, x = m.x ?? 140; const y = m.y ?? H * .5;
      for (const v of morseUnits(m.text)) { if (u < t) break; if (v > 0) fill(x, y - 5, v * gx - 6, 10, rgba(T.color.paper, .92)); x += Math.abs(v) * gx; t += Math.abs(v) * unit; } }
    // words
    for (const w of p.words || []) { if (u < w.at) continue; const k = eoq(seg(u, w.at, w.at + .3));
      X.save(); X.beginPath(); X.rect(w.x - 20 - (w.al === 'right' ? 2000 : 0), w.y - w.s * 1.05, 4000, w.s * 1.3); X.clip();
      txt(w.text.toUpperCase(), w.x, w.y + (1 - k) * w.s, { f: 'band', s: w.s, w: 700, ls: w.ls ?? 2, al: w.al, c: colour(w.c), id: sc.id + '.' + w.text.slice(0, 8), bg: w.c === 'black' ? T.color.red : T.color.black }); X.restore(); }
    X.restore(); reset();
    grain(0, 0, W, H, .06);
    for (const q of p.panels || []) if (q.tag !== false && u >= q.at) srcTag(q.id, q.tx ?? M(), q.ty ?? H - M() + 30, u, { at: q.at + .3, id: sc.id + '.tag.' + q.id, bg: T.color.black });
    if (p.slug) slug(p.slug, u, { at: p.slugAt ?? .2, id: sc.id + '.slug' });
  },
};
