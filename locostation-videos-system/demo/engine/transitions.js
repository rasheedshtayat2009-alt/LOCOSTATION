// Rasheed History · motivated transitions
// Each transition composites two fully rendered scenes (A outgoing, B incoming) at progress k ∈ [0,1].
// The choice is editorial (STYLE.md §6): cut on a sync point, mask/iris when a detail opens into the next scene,
// match when a shape continues, focus for a change of time, dip only for respect (tragedy), band only at a turning point.
import { X, W, H, T, clamp, lerp, eio, eo, ei, ess, fill, rgba, hash } from './core.js';

export const TRANS = {
  cut(A, B, k) { X.drawImage(k < .5 ? A : B, 0, 0); },
  flash(A, B, k) { X.drawImage(k < .5 ? A : B, 0, 0); const f = k < .5 ? k * 2 : 1 - (k - .5) * 2; X.save(); X.globalAlpha = Math.min(T.motion.flash_cap, f * .9); fill(0, 0, W, H, '#fff'); X.restore(); },
  // mask wipe with a soft feathered edge; dir: 'left' | 'right' | 'up' | 'down'
  mask(A, B, k, o = {}) { const e = eio(k), dir = o.dir || 'right'; X.drawImage(A, 0, 0); X.save(); X.beginPath();
    if (dir === 'right') X.rect(0, 0, W * e, H); else if (dir === 'left') X.rect(W * (1 - e), 0, W * e, H); else if (dir === 'down') X.rect(0, 0, W, H * e); else X.rect(0, H * (1 - e), W, H * e);
    X.clip(); X.drawImage(B, 0, 0); X.restore();
    const ex = dir === 'right' ? W * e : dir === 'left' ? W * (1 - e) : null; if (ex !== null && k > 0 && k < 1) { X.save(); X.globalAlpha = .9; fill(ex - 1, 0, 2, H, T.color.paper); X.restore(); } },
  // iris: a circle opens from a point of interest (o.at = [x,y] screen) — the "look closer" door
  iris(A, B, k, o = {}) { const [cx, cy] = o.at || [W / 2, H / 2]; const R = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)) * eio(k);
    X.drawImage(A, 0, 0); X.save(); X.beginPath(); X.arc(cx, cy, Math.max(1, R), 0, Math.PI * 2); X.clip(); X.drawImage(B, 0, 0); X.restore();
    if (k > 0 && k < 1) { X.save(); X.strokeStyle = T.color.red; X.lineWidth = 3; X.beginPath(); X.arc(cx, cy, R, 0, Math.PI * 2); X.stroke(); X.restore(); } },
  // red band at the montage axis (−18°): only at a turning point (Constructivist borrow)
  band(A, B, k) { const e = eio(k), ang = -18 * Math.PI / 180, bw = 300, span = W + H; const p = lerp(-span * .62, span * .62, e);
    X.drawImage(A, 0, 0); X.save(); X.translate(W / 2, H / 2); X.rotate(ang); X.beginPath(); X.rect(-span, -span, span + p, span * 2); X.clip(); X.rotate(-ang); X.translate(-W / 2, -H / 2); X.drawImage(B, 0, 0); X.restore();
    X.save(); X.translate(W / 2, H / 2); X.rotate(ang); fill(p - bw / 2, -span, bw, span * 2, T.color.red); X.restore(); },
  // focus pull: A defocuses, B arrives out of focus and sharpens
  focus(A, B, k) { const b = k < .5 ? ess(k * 2) * 14 : ess((1 - k) * 2) * 14; X.save(); X.filter = `blur(${b.toFixed(2)}px)`; X.drawImage(A, 0, 0); X.globalAlpha = ess(clamp((k - .3) / .4)); X.drawImage(B, 0, 0); X.restore(); },
  // dip to black: respect, a passage of time on a tragic beat (never decorative)
  dip(A, B, k) { if (k < .5) { X.drawImage(A, 0, 0); X.save(); X.globalAlpha = ess(k * 2); fill(0, 0, W, H, T.color.black); X.restore(); } else { X.drawImage(B, 0, 0); X.save(); X.globalAlpha = ess((1 - k) * 2); fill(0, 0, W, H, T.color.black); X.restore(); } },
  // dissolve kept only for match cuts' cross-blend and the end card
  dissolve(A, B, k) { X.drawImage(A, 0, 0); X.save(); X.globalAlpha = ess(k); X.drawImage(B, 0, 0); X.restore(); },
  // match cut: an anchor rectangle in A (oa) becomes the anchor in B (ob); both frames are transformed so the shape continues
  match(A, B, k, o = {}) { const oa = o.a, ob = o.b; if (!oa || !ob) return TRANS.dissolve(A, B, k); const e = eio(k);
    const r = [lerp(oa[0], ob[0], e), lerp(oa[1], ob[1], e), lerp(oa[2], ob[2], e), lerp(oa[3], ob[3], e)];
    const tf = (src) => { const sx = r[2] / src[2], sy = r[3] / src[3]; return [sx, sy, r[0] - src[0] * sx, r[1] - src[1] * sy]; };
    fill(0, 0, W, H, T.color.black);
    X.save(); const [a1, d1, e1, f1] = tf(oa); X.setTransform(a1, 0, 0, d1, e1, f1); X.globalAlpha = 1 - ess(clamp((k - .35) / .4)); X.drawImage(A, 0, 0); X.restore();
    X.save(); const [a2, d2, e2, f2] = tf(ob); X.setTransform(a2, 0, 0, d2, e2, f2); X.globalAlpha = ess(clamp((k - .25) / .45)); X.drawImage(B, 0, 0); X.restore(); X.setTransform(1, 0, 0, 1, 0, 0); },
  // paper sweep: a torn sheet of historical paper slides across (collage borrow) — chapter changes only
  paper(A, B, k) { const e = eio(k), x = lerp(-W * 1.15, W * 1.15, e); X.drawImage(x < 0 ? A : B, 0, 0); X.save(); X.translate(x, 0);
    X.shadowColor = 'rgba(0,0,0,0.6)'; X.shadowBlur = 50; X.shadowOffsetX = 18; X.beginPath(); X.moveTo(0, -20); const r = (i) => hash(i * 7.31) * 22;
    for (let i = 0; i <= 40; i++) X.lineTo(W + r(i) , -20 + i * (H + 40) / 40); X.lineTo(-r(99), H + 20); for (let i = 40; i >= 0; i--) X.lineTo(-r(i + 50), -20 + i * (H + 40) / 40); X.closePath();
    X.fillStyle = T.color.paper; X.fill(); X.restore(); },
};
