// LOCOSTATION · motivated transitions
// Composites two fully rendered scenes (A outgoing, B incoming) at progress k ∈ [0,1]. Adapted from the Rasheed
// History engine's transition compositor (the mechanism is generic editing grammar); dropped the constructivist red
// diagonal "band" (removed per the brief — that aesthetic belongs to kino-montage, not this style) and the collage
// "paper" sweep. Kept: cut, mask, iris, focus, dip, dissolve, match — a calm documentary's actual vocabulary. About
// one transition per scene; most cuts are a plain cut.
import { X, W, H, T, clamp, lerp, eio, eo, ei, ess, fill, rgba } from './core.js';

export const TRANS = {
  cut(A, B, k) { X.drawImage(k < .5 ? A : B, 0, 0); },
  flash(A, B, k) { X.drawImage(k < .5 ? A : B, 0, 0); const f = k < .5 ? k * 2 : 1 - (k - .5) * 2; X.save(); X.globalAlpha = Math.min(T.motion.flash_cap, f * .85); fill(0, 0, W, H, '#fff'); X.restore(); },
  // mask wipe with a soft feathered edge; dir: 'left' | 'right' | 'up' | 'down'
  mask(A, B, k, o = {}) { const e = eio(k), dir = o.dir || 'right'; X.drawImage(A, 0, 0); X.save(); X.beginPath();
    if (dir === 'right') X.rect(0, 0, W * e, H); else if (dir === 'left') X.rect(W * (1 - e), 0, W * e, H); else if (dir === 'down') X.rect(0, 0, W, H * e); else X.rect(0, H * (1 - e), W, H * e);
    X.clip(); X.drawImage(B, 0, 0); X.restore();
    const ex = dir === 'right' ? W * e : dir === 'left' ? W * (1 - e) : null; if (ex !== null && k > 0 && k < 1) { X.save(); X.globalAlpha = .85; fill(ex - 1, 0, 2, H, T.color.copper); X.restore(); } },
  // iris: a circle closes/opens from a point of interest (o.at = [x,y] screen) — "look here, now move on"
  iris(A, B, k, o = {}) { const [cx, cy] = o.at || [W / 2, H / 2]; const R = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)) * eio(k);
    X.drawImage(A, 0, 0); X.save(); X.beginPath(); X.arc(cx, cy, Math.max(1, R), 0, Math.PI * 2); X.clip(); X.drawImage(B, 0, 0); X.restore(); },
  // focus pull: A defocuses, B arrives out of focus and sharpens — a change of place or time
  focus(A, B, k) { const b = k < .5 ? ess(k * 2) * 13 : ess((1 - k) * 2) * 13; X.save(); X.filter = `blur(${b.toFixed(2)}px)`; X.drawImage(A, 0, 0); X.globalAlpha = ess(clamp((k - .3) / .4)); X.drawImage(B, 0, 0); X.restore(); },
  // dip to black: a passage of years, never decorative
  dip(A, B, k) { if (k < .5) { X.drawImage(A, 0, 0); X.save(); X.globalAlpha = ess(k * 2); fill(0, 0, W, H, '#000'); X.restore(); } else { X.drawImage(B, 0, 0); X.save(); X.globalAlpha = ess((1 - k) * 2); fill(0, 0, W, H, '#000'); X.restore(); } },
  // dissolve, kept for match cuts' cross-blend and the end card only
  dissolve(A, B, k) { X.drawImage(A, 0, 0); X.save(); X.globalAlpha = ess(k); X.drawImage(B, 0, 0); X.restore(); },
  // match cut: an anchor rectangle in A (o.a) becomes the anchor in B (o.b) — a wheel becomes a wheel, a headlight a headlight
  match(A, B, k, o = {}) { const oa = o.a, ob = o.b; if (!oa || !ob) return TRANS.dissolve(A, B, k); const e = eio(k);
    const r = [lerp(oa[0], ob[0], e), lerp(oa[1], ob[1], e), lerp(oa[2], ob[2], e), lerp(oa[3], ob[3], e)];
    const tf = (src) => { const sx = r[2] / src[2], sy = r[3] / src[3]; return [sx, sy, r[0] - src[0] * sx, r[1] - src[1] * sy]; };
    fill(0, 0, W, H, '#000');
    X.save(); const [a1, d1, e1, f1] = tf(oa); X.setTransform(a1, 0, 0, d1, e1, f1); X.globalAlpha = 1 - ess(clamp((k - .35) / .4)); X.drawImage(A, 0, 0); X.restore();
    X.save(); const [a2, d2, e2, f2] = tf(ob); X.setTransform(a2, 0, 0, d2, e2, f2); X.globalAlpha = ess(clamp((k - .25) / .45)); X.drawImage(B, 0, 0); X.restore(); X.setTransform(1, 0, 0, 1, 0, 0); },
};
