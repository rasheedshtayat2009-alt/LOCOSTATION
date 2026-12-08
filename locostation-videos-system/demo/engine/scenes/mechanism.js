// LOCOSTATION · concept-specific engineering explanation (scene family 10)
// A true schematic of one named concept, drawn to its own correct principle — never a generic wheel-and-piston loop
// standing in for something else. This milestone ships one: how a steam cylinder and a diesel-electric drive each
// turn a wheel. Two panels on one drafting sheet, ivory line-work on steel, animated only where the mechanism truly
// moves (the crank turns at a steady rate; the diesel engine spins a generator; current — drawn as travelling pulses,
// not as a filled "glow" — reaches the traction motor at the wheel). Technique borrowed from Opuscar's
// precise-mechanism (colour is the structure; cut/animate truthfully) and blueprint (a sheet, drafted in order),
// reimplemented here in flat Canvas2D rather than three.js: at this level of diagram a true 3D engine added
// complexity without adding honesty or clarity.
import { X, W, H, T, clamp, seg, eo, rgba, line, txt, tw } from '../core.js';
import { apply as camApply, reset, preset } from '../camera.js';

function panel(x, y, w, h, title, u, at) {
  const k = eo(seg(u, at, at + .5)); if (k <= 0) return 0;
  X.save(); X.globalAlpha *= k;
  X.strokeStyle = rgba(T.color.ivory, .22); X.lineWidth = 1.2; X.strokeRect(x + .5, y + .5, w - 1, h - 1);
  X.fillStyle = rgba(T.color.steel2, .35); X.fillRect(x, y, w, h);
  txt(title.toUpperCase(), x + 20, y + 34, { f: 'mono', s: 17, w: 600, ls: 1.4, c: T.color.copper_text });
  X.restore(); return k;
}
function wheel(cx, cy, r, ang, drive) {
  X.save(); X.translate(cx, cy);
  X.beginPath(); X.arc(0, 0, r, 0, Math.PI * 2); X.strokeStyle = rgba(T.color.ivory, .85); X.lineWidth = 2.4; X.stroke();
  X.rotate(ang); X.beginPath(); X.moveTo(-r * .8, 0); X.lineTo(r * .8, 0); X.moveTo(0, -r * .8); X.lineTo(0, r * .8);
  X.strokeStyle = rgba(T.color.ivory, .5); X.lineWidth = 1.4; X.stroke();
  if (drive) { X.beginPath(); X.arc(r * .62, 0, 5, 0, Math.PI * 2); X.fillStyle = T.color.rust_text; X.fill(); }
  X.restore();
}
// steam side: cylinder, piston, connecting rod to a crank pin on the driving wheel — a true four-bar slider-crank
function steamSide(x, y, w, h, u, k, t) {
  const cy = y + h * .62, wheelR = h * .22, wx = x + w * .72, crankR = wheelR * .62;
  const ang = t * 2.1;
  const pinX = wx + Math.cos(ang) * crankR, pinY = cy + Math.sin(ang) * crankR;
  const cylY = cy, pistonTravel = 46, baseX = x + w * .16;
  // solve the slider (piston) x from the crank pin via the connecting rod length, constrained to move along cylY
  const rodLen = w * .34;
  const dy = pinY - cylY, dx = Math.sqrt(Math.max(0, rodLen * rodLen - dy * dy));
  const pistonX = pinX - dx;
  X.save(); X.globalAlpha *= k;
  // cylinder
  X.strokeStyle = rgba(T.color.ivory, .7); X.lineWidth = 2; X.strokeRect(baseX, cylY - 22, pistonX - baseX + 60, 44);
  // piston
  X.fillStyle = rgba(T.color.copper, .85); X.fillRect(pistonX - 10, cylY - 20, 20, 40);
  // piston rod + connecting rod
  line(pistonX + 10, cylY, pinX, pinY, rgba(T.color.ivory, .75), 3);
  // crank wheel + driving wheel (same wheel: the crank pin rides on the driving wheel's own rim)
  wheel(wx, cy, wheelR, ang, true);
  X.beginPath(); X.arc(pinX, pinY, 4.5, 0, Math.PI * 2); X.fillStyle = T.color.rust_text; X.fill();
  txt('CYLINDER', baseX, cylY - 34, { f: 'mono', s: 13, w: 500, ls: .8, c: T.color.text2 });
  txt('CONNECTING ROD → CRANK → WHEEL', baseX, y + h - 24, { f: 'mono', s: 13, w: 500, ls: .6, c: T.color.text2 });
  X.restore();
}
// diesel-electric side: engine spins a generator; current (travelling pulses) reaches a traction motor at the wheel
function dieselSide(x, y, w, h, u, k, t) {
  const cy = y + h * .62, genX = x + w * .22, genR = 30, motX = x + w * .76, wheelR = h * .22;
  X.save(); X.globalAlpha *= k;
  X.save(); X.translate(genX, cy); X.beginPath(); X.arc(0, 0, genR, 0, Math.PI * 2); X.strokeStyle = rgba(T.color.ivory, .85); X.lineWidth = 2.2; X.stroke();
  X.rotate(t * 3.4); for (let i = 0; i < 3; i++) { X.rotate(Math.PI * 2 / 3); X.beginPath(); X.moveTo(0, 0); X.lineTo(genR * .8, 0); X.strokeStyle = rgba(T.color.ivory, .5); X.lineWidth = 1.4; X.stroke(); } X.restore();
  txt('DIESEL ENGINE → GENERATOR', x + 10, y + h - 24, { f: 'mono', s: 13, w: 500, ls: .6, c: T.color.text2 });
  // the wire
  const wy = cy; line(genX + genR, wy, motX - wheelR * .9, wy, rgba(T.color.ivory, .5), 2.4);
  // travelling current pulses
  for (let i = 0; i < 4; i++) { const ph = ((t * .9 + i / 4) % 1); const px = genX + genR + ph * (motX - wheelR * .9 - genX - genR);
    X.beginPath(); X.arc(px, wy, 4, 0, Math.PI * 2); X.fillStyle = T.color.copper_text; X.fill(); }
  wheel(motX, cy, wheelR, t * 2.1, true);
  txt('TRACTION MOTOR AT THE WHEEL', motX - wheelR, y + h - 24, { f: 'mono', s: 13, w: 500, ls: .6, c: T.color.text2, al: 'left' });
  X.restore();
}

export default {
  camera(sc) { return preset(sc.cam || { move: 'hold' }, sc.dur); },
  draw(u, sc, cam) {
    const p = sc.p, t = u; // mechanism time == scene time: a steady, honest rate, not sped for effect
    X.save(); X.setTransform(1, 0, 0, 1, 0, 0); camApply(cam, 1);
    txt((p.title || 'TRACTIVE POWER: TWO WAYS TO TURN A WHEEL'), W / 2, 150, { f: 'display', s: 46, w: 700, al: 'center', c: T.color.text, id: sc.id + '.t' });
    txt((p.sub || 'Schematic for illustration, not a measured drawing of one locomotive'), W / 2, 186, { f: 'label', s: 18, w: 400, al: 'center', c: T.color.text2 });
    const pw = W * .40, ph = H * .42, gap = W * .04, x0 = W / 2 - gap / 2 - pw, x1 = W / 2 + gap / 2, y0 = H * .36;
    const k0 = panel(x0, y0, pw, ph, 'Steam — direct drive', u, .15);
    const k1 = panel(x1, y0, pw, ph, 'Diesel-electric — generated drive', u, .3);
    if (k0 > 0) steamSide(x0, y0, pw, ph, u, k0, t);
    if (k1 > 0) dieselSide(x1, y0, pw, ph, u, k1, t);
    const k2 = eo(seg(u, .6, 1.0));
    if (k2 > 0) { X.save(); X.globalAlpha *= k2;
      txt('STEAM — the cylinder drives the wheel directly through a connecting rod and crank', W / 2, y0 + ph + 56, { f: 'label', s: 20, w: 400, al: 'center', c: T.color.text });
      txt('DIESEL-ELECTRIC — the engine turns a generator; electric current turns a traction motor at the wheel', W / 2, y0 + ph + 88, { f: 'label', s: 20, w: 400, al: 'center', c: T.color.text });
      X.restore(); }
    reset(); X.restore();
  },
};
